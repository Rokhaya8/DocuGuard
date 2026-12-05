"""Index de recherche : embeddings des chunks + FAISS."""
import re

import faiss
import numpy as np
from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer

from docuguard.config import EMBED_MODEL, RRF_K, SEARCH_MODE, TOP_K
from docuguard.ingest import chunk_pages, load_pdf


# Le modèle d'embeddings est long à charger : on le garde en mémoire
# après le premier chargement, au lieu de le recharger à chaque appel.
_embedder = None


def get_embedder():
    """Renvoie le modèle d'embeddings, en le chargeant une seule fois."""
    global _embedder
    if _embedder is None:
        _embedder = SentenceTransformer(EMBED_MODEL)
    return _embedder


def embed(texts):
    """Transforme une liste de textes en vecteurs normalisés, au format FAISS."""
    vectors = get_embedder().encode(texts, normalize_embeddings=True)
    return np.asarray(vectors, dtype="float32")
TOKEN_RE = re.compile(r"\w+")


def tokenize(text):
    """Découpe un texte en mots, en minuscules, pour BM25."""
    return TOKEN_RE.findall(text.lower())


class DocIndex:
    """Un document prêt à être interrogé : ses chunks, leur index FAISS et leur index BM25."""

    def __init__(self, pages):
        self.pages = pages
        self.full_text = " ".join(p["text"] for p in pages)
        self.chunks = chunk_pages(pages)

        vectors = embed([c["text"] for c in self.chunks])
        self.index = faiss.IndexFlatIP(vectors.shape[1])
        self.index.add(vectors)

        # Index par mots-clés, sur les mêmes chunks
        self.bm25 = BM25Okapi([tokenize(c["text"]) for c in self.chunks])

    def search(self, query, k=TOP_K, mode=SEARCH_MODE):
        """Renvoie les k chunks les plus pertinents, avec leur similarité cosinus."""
        n = len(self.chunks)

        # 1. Classement par le sens (embeddings) : tous les chunks
        scores, positions = self.index.search(embed([query]), n)
        cosine = {int(p): float(s) for s, p in zip(scores[0], positions[0])}
        dense_rank = {int(p): rang for rang, p in enumerate(positions[0], start=1)}

        if mode == "dense":
            order = [int(p) for p in positions[0]]
        else:
            # 2. Classement par mots-clés (BM25)
            bm25_scores = self.bm25.get_scores(tokenize(query))
            bm25_order = np.argsort(-bm25_scores)  # du plus haut score au plus bas
            bm25_rank = {int(p): rang for rang, p in enumerate(bm25_order, start=1)}

            # 3. Fusion des deux classements par les rangs (RRF)
            rrf = {p: 1 / (RRF_K + dense_rank[p]) + 1 / (RRF_K + bm25_rank[p]) for p in range(n)}
            order = sorted(rrf, key=rrf.get, reverse=True)

        # On garde la similarité cosinus dans "score" : le garde-fou 1 s'en sert
        return [{**self.chunks[p], "score": cosine[p]} for p in order[:k]]


def build_index(pdf_path):
    """Lit un PDF, le découpe et construit son index de recherche."""
    return DocIndex(load_pdf(pdf_path))