import json
from pathlib import Path

import pandas as pd
import pandera.pandas as pa
from pandera.pandas import Check, Column, DataFrameSchema

from src.config import BRONZE_DIR, SILVER_DIR

SILVER_SCHEMA = DataFrameSchema(
    columns={
        "comuna": Column(str, nullable=False),
        "region": Column(str, nullable=False),
        "fecha": Column("datetime64[ns]", nullable=False),
        "temp_max_c": Column(float, checks=[Check.ge(-15.0), Check.le(50.0)], nullable=True),
        "temp_min_c": Column(float, checks=[Check.ge(-25.0), Check.le(45.0)], nullable=True),
        "precipitacion_mm": Column(float, checks=Check.ge(0.0), nullable=True),
        "evapotranspiracion_mm": Column(float, checks=Check.ge(0.0), nullable=True),
        "year": Column(int, checks=Check.ge(2020), nullable=False),
        "month": Column(int, checks=[Check.ge(1), Check.le(12)], nullable=False),
    },
    checks=[
        Check(
            lambda df: (df["temp_max_c"].isna() | df["temp_min_c"].isna() | (df["temp_max_c"] >= df["temp_min_c"])),
            error="temp_max_c no puede ser menor que temp_min_c",
        )
    ],
    unique=["comuna", "fecha"],
    strict=True,
)


def parse_bronze_file(bronze_file: Path) -> pd.DataFrame:
    """Convierte el JSON crudo de Bronze en un DataFrame plano."""
    with open(bronze_file, "r", encoding="utf-8") as f:
        payload = json.load(f)

    rows = []
    for item in payload["records"]:
        daily = item["raw_payload"]["daily"]
        df_loc = pd.DataFrame(
            {
                "comuna": item["comuna"],
                "region": item["region"],
                "fecha": pd.to_datetime(daily["time"]),
                "temp_max_c": pd.to_numeric(daily["temperature_2m_max"], errors="coerce"),
                "temp_min_c": pd.to_numeric(daily["temperature_2m_min"], errors="coerce"),
                "precipitacion_mm": pd.to_numeric(daily["precipitation_sum"], errors="coerce"),
                "evapotranspiracion_mm": pd.to_numeric(daily["et0_fao_evapotranspiration"], errors="coerce"),
            }
        )
        rows.append(df_loc)

    df = pd.concat(rows, ignore_index=True)
    df["year"] = df["fecha"].dt.year.astype(int)
    df["month"] = df["fecha"].dt.month.astype(int)
    return df


def transform_to_silver(bronze_file: Path | None = None, silver_dir: Path = SILVER_DIR) -> None:
    """Realiza merge idempotente por partición year/month, valida con Pandera y escribe Parquet."""
    if bronze_file is None:
        bronze_files = sorted(BRONZE_DIR.glob("extract_*.json"))
        if not bronze_files:
            raise FileNotFoundError("No hay archivos en Bronze para procesar.")
        bronze_file = bronze_files[-1]

    df_new = parse_bronze_file(bronze_file)
    partitions = df_new[["year", "month"]].drop_duplicates().to_dict("records")

    for part in partitions:
        yr, mo = part["year"], part["month"]
        part_dir = silver_dir / f"year={yr}" / f"month={mo:02d}"
        part_file = part_dir / "data.parquet"

        df_slice = df_new[(df_new["year"] == yr) & (df_new["month"] == mo)].copy()

        if part_file.exists():
            df_existing = pd.read_parquet(part_file)
            df_existing["year"] = yr
            df_existing["month"] = mo
            df_merged = pd.concat([df_existing, df_slice], ignore_index=True)
            df_merged = df_merged.drop_duplicates(subset=["comuna", "fecha"], keep="last")
        else:
            df_merged = df_slice.drop_duplicates(subset=["comuna", "fecha"], keep="last")

        df_merged = df_merged.sort_values(["comuna", "fecha"]).reset_index(drop=True)
        df_validated = SILVER_SCHEMA.validate(df_merged)

        part_dir.mkdir(parents=True, exist_ok=True)
        df_validated.drop(columns=["year", "month"]).to_parquet(part_file, index=False)

    print(f"Transformación a Silver completada ({len(partitions)} particiones actualizadas).")


if __name__ == "__main__":
    transform_to_silver()
