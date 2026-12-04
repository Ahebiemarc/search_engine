"""Moteur « maison » : notre index inversé écrit from scratch."""
import time

import config
from src.analysis import Analyzer
from src.corpus import Document, load_corpus
from src.engines.base import Hit, SearchEngine, SearchResponse
from src.index import InvertedIndex
from src.query import QueryProcessor, analyze_query, split_query
from src.ranking import get_scorer


class CustomEngine(SearchEngine):
    name = "custom"
    label = "Index inversé maison"
    rankings = ("bm25", "tfidf")

    def __init__(self):
        self.index: InvertedIndex | None = None

    def build(self, docs: list[Document]) -> None:
        index = InvertedIndex(Analyzer(), config.TITLE_BOOST)
        for d in docs:
            index.add(d)
        index.finalize()
        index.save(config.CUSTOM_INDEX_PATH)
        self.index = index

    def _load(self) -> None:
        """Charge l'index sauvegardé ; le reconstruit s'il est absent ou plus ancien que le corpus."""
        corpus = config.active_corpus_path()
        pkl = config.CUSTOM_INDEX_PATH
        if pkl.exists() and pkl.stat().st_mtime >= corpus.stat().st_mtime:
            self.index = InvertedIndex.load(pkl)
        else:
            self.build(load_corpus(corpus))

    def is_ready(self) -> tuple[bool, str]:
        if self.index is None:
            try:
                self._load()
            except Exception as exc:  # corpus manquant, etc.
                return False, f"Impossible de charger l'index : {exc}"
        return True, ""

    def search(self, query, k=10, mode="OR", ranking="bm25") -> SearchResponse:
        t0 = time.perf_counter()
        idx = self.index
        pq = analyze_query(split_query(query), idx.analyzer)
        candidates = QueryProcessor(idx).candidates(pq, mode)
        scorer = get_scorer(ranking)
        scored = sorted(((scorer.score(idx, d, pq.scoring_terms), d) for d in candidates),
                        key=lambda x: (-x[0], x[1]))
        hits = [Hit(d, idx.docs[d].title, idx.docs[d].abstract, s, idx.docs[d].url) for s, d in scored[:k]]
        return SearchResponse(hits, len(candidates), (time.perf_counter() - t0) * 1000)
