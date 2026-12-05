"""Expérience : comparer le sens de plusieurs phrases avec des embeddings."""
from sentence_transformers import SentenceTransformer

from docuguard.config import EMBED_MODEL

model = SentenceTransformer(EMBED_MODEL)

question = "Quel pourcentage des besoins humanitaires a été financé ?"
phrases = [
    "Les donateurs ont versé 16 milliards de dollars, soit 35 % des besoins.",
    "Seule une petite partie de l'argent nécessaire a été donnée.",
    "Le Conseil de sécurité a adopté une cinquantaine de résolutions.",
    "J'aime les croissants au beurre.",
        "35 % des chefs de mission sont des femmes.",
]

# Transforme chaque texte en vecteur normalisé (longueur 1)
question_vector = model.encode(question, normalize_embeddings=True)
phrase_vectors = model.encode(phrases, normalize_embeddings=True)

print("Nombre de nombres dans un vecteur :", len(question_vector))
print("Les 5 premiers :", question_vector[:5], "\n")

print(f"Question : {question}\n")
for phrase, vector in zip(phrases, phrase_vectors):
    score = float(question_vector @ vector)  # @ = produit scalaire = similarité cosinus
    print(f"{score:.3f}  {phrase}")