"""Configuration centrale : chemins, paramètres Elasticsearch, constantes."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"

# --- Corpus ---------------------------------------------------------------
CORPUS_PATH = DATA_DIR / "corpus.jsonl"                # créé par `python cli.py fetch`
SAMPLE_CORPUS_PATH = DATA_DIR / "sample_corpus.jsonl"  # petit corpus de démo (fourni)
ARXIV_CATEGORIES = ("cs.AI", "cs.LO")                  # IA + logique (raisonnement automatique)

# --- Index ----------------------------------------------------------------
CUSTOM_INDEX_PATH = DATA_DIR / "index_custom.pkl"
WHOOSH_DIR = DATA_DIR / "index_whoosh"
ES_URL = os.getenv("ES_URL", "http://localhost:9200")
ES_INDEX = os.getenv("ES_INDEX", "articles")
TITLE_BOOST = 2        # un mot du titre compte 2 fois plus qu'un mot du résumé

# --- Évaluation -----------------------------------------------------------
POOL_PATH = DATA_DIR / "pool.json"                     # jugements de pertinence (à annoter)
JUDGMENTS_SAMPLE = DATA_DIR / "judgments_sample.json"  # jugements du corpus de démo
DEFAULT_QUERIES = [
    "automated theorem proving", "SAT solver", "description logic ontology",
    "knowledge graph", "language models reasoning", "reinforcement learning", "BM25 ranking",
]


def active_corpus_path() -> Path:
    """Utilise le vrai corpus s'il existe, sinon le corpus de démonstration."""
    return CORPUS_PATH if CORPUS_PATH.exists() else SAMPLE_CORPUS_PATH
