import json
from pathlib import Path

import duckdb
import pandas as pd
import pandera.errors as pa_errors
import pytest

from src.gold import build_gold_layer
from src.transform import transform_to_silver


def _write_sample_bronze(path: Path, temp_max_day2: float = 22.0) -> Path:
    payload = {
        "extracted_at_utc": "2026-12-14T00:00:00+00:00",
        "start_date": "2026-12-01",
        "end_date": "2026-12-02",
        "records": [
            {
                "comuna": "Yungay",
                "region": "Ñuble",
                "raw_payload": {
                    "daily": {
                        "time": ["2026-12-01", "2026-12-02"],
                        "temperature_2m_max": [20.0, temp_max_day2],
                        "temperature_2m_min": [5.0, -1.0],
                        "precipitation_sum": [10.0, 0.0],
                        "et0_fao_evapotranspiration": [3.0, 4.0],
                    }
                },
            }
        ],
    }
    bronze_file = path / "extract_test.json"
    bronze_file.write_text(json.dumps(payload), encoding="utf-8")
    return bronze_file


def test_transform_is_idempotent(tmp_path: Path) -> None:
    silver_dir = tmp_path / "silver"
    b1 = _write_sample_bronze(tmp_path, temp_max_day2=22.0)
    transform_to_silver(bronze_file=b1, silver_dir=silver_dir)

    # Segunda ejecución con dato corregido para el día 2: no debe duplicar filas
    b2 = _write_sample_bronze(tmp_path, temp_max_day2=24.5)
    transform_to_silver(bronze_file=b2, silver_dir=silver_dir)

    df = pd.read_parquet(silver_dir / "year=2026" / "month=12" / "data.parquet")
    assert len(df) == 2
    assert df.loc[df["fecha"] == "2026-12-02", "temp_max_c"].iloc[0] == 24.5


def test_pandera_blocks_invalid_temperatures(tmp_path: Path) -> None:
    silver_dir = tmp_path / "silver"
    # temp_max (-5.0) < temp_min (-1.0) debe fallar
    b_invalid = _write_sample_bronze(tmp_path, temp_max_day2=-5.0)

    with pytest.raises(pa_errors.SchemaError):
        transform_to_silver(bronze_file=b_invalid, silver_dir=silver_dir)


def test_gold_layer_metrics(tmp_path: Path) -> None:
    silver_dir = tmp_path / "silver"
    gold_dir = tmp_path / "gold"
    b1 = _write_sample_bronze(tmp_path, temp_max_day2=22.0)
    transform_to_silver(bronze_file=b1, silver_dir=silver_dir)

    gold_file = build_gold_layer(silver_dir=silver_dir, gold_dir=gold_dir)
    res = duckdb.sql(f"SELECT balance_hidrico_mm, dias_helada FROM '{gold_file}'").fetchall()[0]

    assert res[0] == 3.0  # (10 + 0) - (3 + 4) = 3.0
    assert res[1] == 1    # un día con temp_min = -1.0
