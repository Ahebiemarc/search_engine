"""Moteur Whoosh : bibliothèque Python d'indexation (BM25F / TF-IDF)."""
import time

import config
from src.corpus import Document
from src.engines.base import Hit, SearchEngine, SearchResponse
from src.query import split_query


class WhooshEngine(SearchEngine):
    name = "whoosh"
    label = "Whoosh"
    rankings = ("bm25", "tfidf")

    def build(self, docs: list[Document]) -> None:
        from whoosh import index as windex
        from whoosh.analysis import StemmingAnalyzer
        from whoosh.fields import ID, TEXT, Schema

        analyzer = StemmingAnalyzer()
        schema = Schema(doc_id=ID(stored=True, unique=True),
                        title=TEXT(stored=True, analyzer=analyzer),
                        abstract=TEXT(stored=True, analyzer=analyzer),
                        url=ID(stored=True))
        config.WHOOSH_DIR.mkdir(parents=True, exist_ok=True)
        ix = windex.create_in(str(config.WHOOSH_DIR), schema)
        writer = ix.writer()
        for d in docs:
            writer.add_document(doc_id=d.doc_id, title=d.title, abstract=d.abstract, url=d.url)
        writer.commit()

    def is_ready(self) -> tuple[bool, str]:
        try:
            from whoosh import index as windex
        except ImportError:
            return False, "Whoosh n'est pas installé : pip install whoosh"
        if not (config.WHOOSH_DIR.exists() and windex.exists_in(str(config.WHOOSH_DIR))):
            return False, "Index Whoosh absent : lancez  python cli.py index --engine whoosh"
        return True, ""

    def search(self, query, k=10, mode="OR", ranking="bm25") -> SearchResponse:
        from whoosh import index as windex, scoring
        from whoosh.qparser import AndGroup, MultifieldParser, OrGroup
        from whoosh.query import AndNot

        t0 = time.perf_counter()
        ix = windex.open_dir(str(config.WHOOSH_DIR))
        parser = MultifieldParser(["title", "abstract"], ix.schema,
                                  fieldboosts={"title": config.TITLE_BOOST},
                                  group=AndGroup if mode == "AND" else OrGroup)
        raw = split_query(query)                     # même syntaxe que notre moteur
        positive = " ".join(raw.terms + [f'"{p}"' for p in raw.phrases])
        q = parser.parse(positive)
        if raw.excluded:
            q = AndNot(q, parser.parse(" ".join(raw.excluded)))
        weighting = scoring.BM25F() if ranking == "bm25" else scoring.TF_IDF()
        with ix.searcher(weighting=weighting) as searcher:
            res = searcher.search(q, limit=k)
            hits = [Hit(r["doc_id"], r["title"], r["abstract"], float(r.score), r.get("url", ""))
                    for r in res]
            total = len(res)
        return SearchResponse(hits, total, (time.perf_counter() - t0) * 1000)
