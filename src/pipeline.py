from src.extract import extract_weather_data
from src.gold import build_gold_layer
from src.transform import transform_to_silver


def run_pipeline() -> None:
    """Ejecuta el flujo completo Bronze -> Silver -> Gold de forma incremental."""
    print("=== Iniciando pipeline Agroclima ===")
    bronze_file = extract_weather_data()

    if bronze_file is None:
        print("Pipeline finalizado: sin datos nuevos.")
        return

    transform_to_silver(bronze_file=bronze_file)
    build_gold_layer()
    print("=== Pipeline finalizado con éxito ===")


if __name__ == "__main__":
    run_pipeline()
