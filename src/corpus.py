"""Étape 0 : obtenir et charger le corpus (articles de recherche)."""
import json
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass, asdict
from pathlib import Path

ATOM = {"a": "http://www.w3.org/2005/Atom"}


@dataclass
class Document:
    doc_id: str
    title: str
    abstract: str
    url: str = ""


def load_corpus(path: Path) -> list[Document]:
    """Lit un fichier JSONL (une ligne = un article)."""
    with open(path, encoding="utf-8") as f:
        return [Document(**json.loads(line)) for line in f if line.strip()]


def save_corpus(docs: list[Document], path: Path) -> None:
    with open(path, "w", encoding="utf-8") as f:
        for d in docs:
            f.write(json.dumps(asdict(d), ensure_ascii=False) + "\n")


def fetch_arxiv(n: int, categories: tuple[str, ...], out_path: Path) -> int:
    """Télécharge ~n articles (titre + résumé) depuis l'API publique d'arXiv.

    On répartit n entre les catégories, par pages de 200, avec une pause de 3 s
    entre deux requêtes (demandé par arXiv pour ne pas surcharger leur serveur).
    """
    per_cat, docs = n // len(categories), {}
    for cat in categories:
        for start in range(0, per_cat, 200):
            params = urllib.parse.urlencode({
                "search_query": f"cat:{cat}", "start": start,
                "max_results": min(200, per_cat - start),
                "sortBy": "submittedDate", "sortOrder": "descending"})
            with urllib.request.urlopen(f"https://export.arxiv.org/api/query?{params}", timeout=60) as r:
                root = ET.fromstring(r.read())
            for e in root.findall("a:entry", ATOM):
                url = e.find("a:id", ATOM).text.strip()
                doc_id = url.rsplit("/", 1)[-1]
                docs[doc_id] = Document(
                    doc_id=doc_id,
                    title=" ".join(e.find("a:title", ATOM).text.split()),
                    abstract=" ".join(e.find("a:summary", ATOM).text.split()),
                    url=url)
            print(f"  {cat}: {min(start + 200, per_cat)}/{per_cat}")
            time.sleep(3)
    save_corpus(list(docs.values()), out_path)
    return len(docs)
