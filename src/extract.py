import json
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import duckdb
import requests

from src.config import (
    API_LAG_DAYS,
    BRONZE_DIR,
    COMUNAS,
    DAILY_VARIABLES,
    DEFAULT_START_DATE,
    LOOKBACK_DAYS,
    OPEN_METEO_ARCHIVE_URL,
    SILVER_DIR,
)


def get_start_date(silver_dir: Path = SILVER_DIR) -> date:
    """Obtiene la fecha de inicio revisando el watermark en Silver o usando el historial por defecto."""
    parquet_files = list(silver_dir.rglob("*.parquet"))
    if not parquet_files:
        return date.fromisoformat(DEFAULT_START_DATE)

    pattern = str(silver_dir / "**" / "*.parquet")
    query = f"SELECT MAX(fecha) FROM read_parquet('{pattern}', hive_partitioning=true)"
    max_fecha = duckdb.sql(query).limit(1).fetchall()[0][0]

    if max_fecha is None:
        return date.fromisoformat(DEFAULT_START_DATE)

    if isinstance(max_fecha, str):
        max_fecha = date.fromisoformat(max_fecha[:10])
    elif isinstance(max_fecha, datetime):
        max_fecha = max_fecha.date()

    return max_fecha - timedelta(days=LOOKBACK_DAYS)


def extract_weather_data(
    start_date: date | None = None,
    end_date: date | None = None,
    bronze_dir: Path = BRONZE_DIR,
) -> Path | None:
    """Extrae datos diarios de Open-Meteo y guarda el JSON crudo en la capa Bronze."""
    bronze_dir.mkdir(parents=True, exist_ok=True)

    start = start_date or get_start_date()
    end = end_date or (date.today() - timedelta(days=API_LAG_DAYS))

    if start > end:
        print(f"Nada nuevo que extraer: start_date ({start}) > end_date ({end}).")
        return None

    print(f"Extrayendo datos desde {start} hasta {end} para {len(COMUNAS)} comunas...")
    resultados = []

    for loc in COMUNAS:
        params = {
            "latitude": loc["lat"],
            "longitude": loc["lon"],
            "start_date": start.isoformat(),
            "end_date": end.isoformat(),
            "daily": ",".join(DAILY_VARIABLES),
            "timezone": "America/Santiago",
        }
        response = requests.get(OPEN_METEO_ARCHIVE_URL, params=params, timeout=30)
        response.raise_for_status()

        resultados.append(
            {
                "comuna": loc["comuna"],
                "region": loc["region"],
                "raw_payload": response.json(),
            }
        )
        time.sleep(0.2)

    payload_bronze = {
        "extracted_at_utc": datetime.now(timezone.utc).isoformat(),
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
        "records": resultados,
    }

    output_file = bronze_dir / f"extract_{date.today().isoformat()}.json"
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(payload_bronze, f, ensure_ascii=False, indent=2)

    print(f"Extracción exitosa. Archivo guardado en: {output_file}")
    return output_file


if __name__ == "__main__":
    extract_weather_data()
