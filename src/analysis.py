"""Étape 1 : ANALYSE DES DOCUMENTS.

Transforme un texte brut en une liste de « termes » normalisés :
    "The Provers are PROVING theorems!"  ->  ["prov", "prov", "theorem"]
Le même analyseur est utilisé pour les documents ET pour les requêtes,
sinon un mot de la requête ne retrouverait jamais le mot de l'index.
"""
import re
import unicodedata

STOPWORDS = frozenset("""a an the of and or in on for to with by from at as is are was were be been being
this that these those it its we our us can could may might which using use used based via into than then
also such not no but if their they them has have had do does did however paper propose proposed show shows
shown approach method methods result results study studies present new""".split())

SUFFIXES = ("ization", "isation", "ational", "ations", "ation", "ments", "ment", "ingly", "ing",
            "ness", "ities", "ity", "ies", "ers", "er", "ed", "es", "s", "ly")

_TOKEN = re.compile(r"[a-z0-9]+")


def normalize(text: str) -> str:
    """Minuscules + suppression des accents (é -> e)."""
    decomposed = unicodedata.normalize("NFKD", text)
    return "".join(c for c in decomposed if not unicodedata.combining(c)).lower()


def stem(word: str) -> str:
    """Racinisation légère : coupe les suffixes anglais fréquents (proving/prover -> prov)."""
    if len(word) <= 3:
        return word
    for suf in SUFFIXES:
        if word.endswith(suf) and len(word) - len(suf) >= 3:
            if suf == "s" and word.endswith("ss"):      # "process" ne doit pas devenir "proces"
                continue
            return word[: -len(suf)] + ("y" if suf == "ies" else "")
    return word


class Analyzer:
    """Pipeline : normalisation -> tokenisation -> mots vides -> racinisation."""

    def __init__(self, stopwords=STOPWORDS, stemming: bool = True):
        self.stopwords = stopwords
        self.stemming = stemming

    def tokenize(self, text: str) -> list[str]:
        return _TOKEN.findall(normalize(text))

    def analyze(self, text: str) -> list[str]:
        terms = []
        for tok in self.tokenize(text):
            if tok in self.stopwords or len(tok) < 2:
                continue
            terms.append(stem(tok) if self.stemming else tok)
        return terms
