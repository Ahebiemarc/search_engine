"""Interface commune : les 3 moteurs se manipulent exactement de la même façon."""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field

from src.corpus import Document


@dataclass
class Hit:
    doc_id: str
    title: str
    abstract: str
    score: float
    url: str = ""


@dataclass
class SearchResponse:
    hits: list[Hit] = field(default_factory=list)
    total: int = 0            # nombre total de documents correspondants
    elapsed_ms: float = 0.0   # temps de recherche


class SearchEngine(ABC):
    name: str = ""
    label: str = ""
    rankings: tuple[str, ...] = ("bm25",)   # fonctions de score supportées

    @abstractmethod
    def build(self, docs: list[Document]) -> None:
        """Construit (ou reconstruit) l'index à partir des documents."""

    @abstractmethod
    def search(self, query: str, k: int = 10, mode: str = "OR", ranking: str = "bm25") -> SearchResponse:
        """Retourne les k meilleurs documents."""

    @abstractmethod
    def is_ready(self) -> tuple[bool, str]:
        """(prêt ?, message d'aide si non prêt)."""
