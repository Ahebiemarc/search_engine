"""Registre des moteurs disponibles."""
from src.engines.base import SearchEngine
from src.engines.custom import CustomEngine
from src.engines.elastic import ElasticEngine
from src.engines.whoosh_engine import WhooshEngine

_ENGINES: dict[str, SearchEngine] = {}


def get_engines() -> dict[str, SearchEngine]:
    """Un seul exemplaire de chaque moteur (l'index maison reste en mémoire)."""
    if not _ENGINES:
        for cls in (CustomEngine, WhooshEngine, ElasticEngine):
            _ENGINES[cls.name] = cls()
    return _ENGINES
