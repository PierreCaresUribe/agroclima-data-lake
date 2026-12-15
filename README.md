# Agroclima Ñuble & Biobío — Data Lake Pipeline

Pipeline de ingeniería de datos **incremental, idempotente y contenedorizado** que extrae registros meteorológicos diarios de comunas de Ñuble y Biobío (Chillán, Yungay, San Carlos, Los Ángeles y Concepción), valida calidad con contratos de datos y genera métricas analíticas para BI.

## Arquitectura (Bronze / Silver / Gold)
`Open-Meteo API` ➔ `Bronze (JSON)` ➔ `Pandera` ➔ `Silver (Parquet)` ➔ `Gold (DuckDB SQL)`

- **Extracción Incremental (`src/extract.py`):** Consulta el *watermark* (`MAX(fecha)`) con DuckDB y aplica un *lookback* de 5 días para corregir ajustes tardíos sin re-descargar todo el historial.
- **Calidad y Parquet (`src/transform.py`):** Realiza merge por partición (`year=YYYY/month=MM`) deduplicando por `(comuna, fecha)`, valida consistencia física con **Pandera** y guarda en **Parquet**.
- **Capa Gold (`src/gold.py`):** Calcula balance hídrico mensual, días de helada y variación mensual (`LAG`) usando SQL en **DuckDB**.
- **Calidad de Software:** Tests aislados con **pytest**, empaquetado con **Docker Compose** e integración continua en **GitHub Actions**.

## Stack Tecnológico (100% Open-Source)
- Python 3.12: requests, pandas, pyarrow, pandera
- Almacenamiento y SQL: Apache Parquet + DuckDB
- Testing, CI y Contenedores: pytest, GitHub Actions, Docker y Docker Compose

## Ejecución Rápida
- Pruebas automáticas: docker compose run --rm tests
- Pipeline incremental: docker compose run --rm pipeline

## Licencia de Datos
Datos obtenidos desde Open-Meteo Historical Weather API bajo licencia CC BY 4.0.
