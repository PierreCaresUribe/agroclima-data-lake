from pathlib import Path

import duckdb

from src.config import GOLD_DIR, SILVER_DIR


def build_gold_layer(silver_dir: Path = SILVER_DIR, gold_dir: Path = GOLD_DIR) -> Path:
    """Agrega métricas agroclimáticas mensuales desde Silver usando DuckDB y guarda en Gold."""
    gold_dir.mkdir(parents=True, exist_ok=True)
    silver_pattern = str(silver_dir / "**" / "*.parquet")
    output_file = gold_dir / "resumen_mensual_agroclima.parquet"

    query = f"""
    WITH mensual AS (
        SELECT
            comuna,
            region,
            year,
            month,
            ROUND(AVG(temp_max_c), 2) AS temp_max_promedio_c,
            ROUND(AVG(temp_min_c), 2) AS temp_min_promedio_c,
            ROUND(SUM(precipitacion_mm), 2) AS precipitacion_total_mm,
            ROUND(SUM(evapotranspiracion_mm), 2) AS evapotranspiracion_total_mm,
            ROUND(SUM(precipitacion_mm) - SUM(evapotranspiracion_mm), 2) AS balance_hidrico_mm,
            SUM(CASE WHEN temp_min_c <= 0 THEN 1 ELSE 0 END) AS dias_helada,
            SUM(CASE WHEN temp_max_c >= 30 THEN 1 ELSE 0 END) AS dias_calor_extremo,
            COUNT(*) AS dias_registrados
        FROM read_parquet('{silver_pattern}', hive_partitioning=true)
        GROUP BY comuna, region, year, month
    )
    SELECT
        *,
        ROUND(
            precipitacion_total_mm - LAG(precipitacion_total_mm) OVER (
                PARTITION BY comuna ORDER BY year, month
            ),
            2
        ) AS variacion_lluvia_mes_anterior_mm
    FROM mensual
    ORDER BY comuna, year, month
    """

    duckdb.sql(f"COPY ({query}) TO '{output_file}' (FORMAT PARQUET)")
    print(f"Capa Gold generada en: {output_file}")
    return output_file


if __name__ == "__main__":
    build_gold_layer()
