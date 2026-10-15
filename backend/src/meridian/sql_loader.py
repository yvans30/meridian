from functools import cache
from importlib.resources import files


@cache
def load_sql(name: str) -> str:
    return files("meridian.sql").joinpath(f"{name}.sql").read_text()
