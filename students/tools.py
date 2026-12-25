"""Narzędzia na subdomenach. Domena trafia do CORS i listy adresów powrotu dopiero, gdy narzędzie jest podłączone."""
import json
from functools import lru_cache
from pathlib import Path

from django.conf import settings

NAMES = {
    "sql-playground": "SQL Playground",
    "algorithm-lab": "Algorithm Lab",
    "web-dev-academy": "Web Dev Academy",
    "net-lab": "NetLab",
    "byte-war": "Byte War",
    "code-lab": "Code Lab",
    "web-academy": "Web Academy",
    "inf03": "Egzamin INF.03",
    "schema-lab": "Schema Lab",
}


def origins():
    """{slug: origin} podłączonych narzędzi."""
    return settings.STUDENT_TOOL_ORIGINS


def tool_for_origin(origin):
    return next((slug for slug, value in origins().items() if value == origin), None)


@lru_cache
def catalog(tool):
    """{id zadania: opis}. Brak pliku = narzędzie bez listy zadań, w panelu widać wtedy same id."""
    path = Path(__file__).parent / "catalog" / f"{tool}.json"
    return json.loads(path.read_text(encoding="utf-8")) if tool in NAMES and path.exists() else {}


def tool_name(tool):
    return NAMES.get(tool, tool)


def task_label(tool, task_id):
    return catalog(tool).get(task_id, task_id)
