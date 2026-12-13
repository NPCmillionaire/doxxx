"""Spark username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_spark_ru(user):
    url = f"https://spark.ru/startup/{user}"
    show_url = f"https://spark.ru/startup/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
