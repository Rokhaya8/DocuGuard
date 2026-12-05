"""Index de recherche : embeddings des chunks + FAISS."""
import faiss
import numpy as np
from sentence_transformers import SentenceTransformer

from docuguard.config import EMBED_MODEL, TOP_K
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


class DocIndex:
    """Un document prêt à être interrogé : ses chunks et leur index FAISS."""

    def __init__(self, pages):
        self.pages = pages
        # Texte complet, pour vérifier plus tard que les citations existent
        self.full_text = " ".join(p["text"] for p in pages)
        self.chunks = chunk_pages(pages)

        vectors = embed([c["text"] for c in self.chunks])
        # Index de la bonne dimension (384), puis ajout de tous les vecteurs
        self.index = faiss.IndexFlatIP(vectors.shape[1])
        self.index.add(vectors)

    def search(self, query, k=TOP_K):
        """Renvoie les k chunks les plus proches de la question, avec leur score."""
        query_vector = embed([query])
        scores, positions = self.index.search(query_vector, k)

        results = []
        for score, position in zip(scores[0], positions[0]):
            if position == -1:  # FAISS renvoie -1 s'il y a moins de k chunks
                continue
            results.append({**self.chunks[position], "score": float(score)})
        return results


def build_index(pdf_path):
    """Lit un PDF, le découpe et construit son index de recherche."""
    return DocIndex(load_pdf(pdf_path))