# Agroclima Ñuble & Biobío — Data Lake Pipeline

![CI - Tests Pipeline Agroclima](https://github.com/PierreCaresUribe/agroclima-data-lake/actions/workflows/ci.yml/badge.svg)

Pipeline de ingeniería de datos **incremental, idempotente y contenedorizado** que extrae registros meteorológicos diarios de comunas de Ñuble y Biobío (Chillán, Yungay, San Carlos, Los Ángeles y Concepción), valida calidad con contratos de datos y genera métricas analíticas para BI.

## Arquitectura (Bronze / Silver / Gold)
`Open-Meteo API` ➔ `Bronze (JSON)` ➔ `Pandera` ➔ `Silver (Parquet)` ➔ `Gold (DuckDB SQL)`

- **Extracción Incremental (`src/extract.py`):** Consulta el *watermark* (`MAX(fecha)`) con DuckDB y aplica un *lookback* de 5 días para corregir ajustes tardíos sin re-descargar todo el historial.
- **Calidad y Parquet (`src/transform.py`):** Realiza merge por partición (`year=YYYY/month=MM`) deduplicando por `(comuna, fecha)`, valida consistencia física con **Pandera** y guarda en **Parquet**.
- **Capa Gold (`src/gold.py`):** Calcula balance hídrico mensual, días de helada, días de calor extremo y variación intermensual (`LAG`) usando SQL en **DuckDB**.
- **Calidad de Software:** Tests aislados con **pytest**, empaquetado con **Docker Compose** e integración continua en **GitHub Actions**.

## Ejemplo de Salida — Capa Gold (Yungay, 2025)
Consulta ejecutada con DuckDB sobre `data/gold/resumen_mensual_agroclima.parquet`:

| Comuna | Año | Mes | Precipitación (mm) | Balance Hídrico (mm) | Días Helada | Variación Mes Anterior (mm) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Yungay | 2025 | 01 | 7.6 | -209.72 | 0 | NULL |
| Yungay | 2025 | 02 | 1.2 | -176.28 | 0 | -6.4 |
| Yungay | 2025 | 03 | 55.0 | -78.43 | 0 | 53.8 |
| Yungay | 2025 | 04 | 122.4 | 59.20 | 0 | 67.4 |
| Yungay | 2025 | 05 | 182.7 | 140.10 | 0 | 60.3 |
| Yungay | 2025 | 06 | 168.4 | 132.79 | 6 | -14.3 |

## Stack Tecnológico y Ejecución
- **Stack:** Python 3.12 (`requests`, `pandas`, `pyarrow`, `pandera`), Apache Parquet, DuckDB, `pytest`, Docker Compose y GitHub Actions.
- **Pruebas:** `docker compose run --rm tests`
- **Pipeline:** `docker compose run --rm pipeline`

## Licencias
- **Código fuente:** Licencia MIT (ver archivo `LICENSE`).
- **Datos:** Obtenidos desde Open-Meteo Historical Weather API bajo licencia CC BY 4.0.
