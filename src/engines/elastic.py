"""Moteur Elasticsearch : serveur de recherche (BM25 par défaut), lancé dans Docker."""
import time

import config
from src.corpus import Document
from src.engines.base import Hit, SearchEngine, SearchResponse


class ElasticEngine(SearchEngine):
    name = "elastic"
    label = "Elasticsearch"
    rankings = ("bm25",)

    def _client(self):
        from elasticsearch import Elasticsearch
        return Elasticsearch(config.ES_URL, request_timeout=10)

    def build(self, docs: list[Document]) -> None:
        from elasticsearch import helpers
        es = self._client()
        if es.indices.exists(index=config.ES_INDEX):
            es.indices.delete(index=config.ES_INDEX)
        es.indices.create(index=config.ES_INDEX, mappings={"properties": {
            "doc_id": {"type": "keyword"},
            "title": {"type": "text", "analyzer": "english"},
            "abstract": {"type": "text", "analyzer": "english"},
            "url": {"type": "keyword"}}})
        helpers.bulk(es, ({"_index": config.ES_INDEX, "_id": d.doc_id,
                           "_source": {"doc_id": d.doc_id, "title": d.title,
                                       "abstract": d.abstract, "url": d.url}} for d in docs))
        es.indices.refresh(index=config.ES_INDEX)

    def is_ready(self) -> tuple[bool, str]:
        try:
            es = self._client()
            if not es.ping():
                return False, "Elasticsearch ne répond pas : lancez  docker compose up -d"
            if not es.indices.exists(index=config.ES_INDEX):
                return False, "Index absent : lancez  python cli.py index --engine elastic"
        except ImportError:
            return False, "Client non installé : pip install elasticsearch"
        except Exception:
            return False, "Elasticsearch ne répond pas : lancez  docker compose up -d"
        return True, ""

    def search(self, query, k=10, mode="OR", ranking="bm25") -> SearchResponse:
        t0 = time.perf_counter()
        # simple_query_string comprend "phrases exactes" et -exclusions, comme notre moteur
        res = self._client().search(
            index=config.ES_INDEX, size=k, track_total_hits=True,
            query={"simple_query_string": {
                "query": query, "default_operator": mode.lower(),
                "fields": [f"title^{config.TITLE_BOOST}", "abstract"]}})
        hits = [Hit(h["_source"]["doc_id"], h["_source"]["title"], h["_source"]["abstract"],
                    float(h["_score"]), h["_source"].get("url", "")) for h in res["hits"]["hits"]]
        return SearchResponse(hits, res["hits"]["total"]["value"], (time.perf_counter() - t0) * 1000)
