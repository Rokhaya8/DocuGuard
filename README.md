# DocuGuard

**Un agent IA qui répond à vos questions sur un document PDF en s'appuyant uniquement sur son contenu, pour des réponses fiables et toujours sourcées.**

---

## Pourquoi

Les LLM ont tendance à inventer des réponses plausibles. Sur un rapport, un cours ou un manuel, une réponse fausse mais convaincante est pire que pas de réponse.

DocuGuard ne s'appuie que sur le document : chaque réponse est accompagnée de l'extrait exact qui la justifie et de sa page, vérifiés automatiquement. Si l'information n'y figure pas, il le signale.

## Ce qu'il fait

- **Répondre à une question précise**, avec l'extrait et la page qui la justifient.
- **Produire une fiche de synthèse** : résumé, points clés, chiffres clés, définitions et éléments à retenir, chacun avec sa preuve.
- **Signaler une information absente** plutôt que l'inventer, même quand le LLM la connaît par ailleurs.

Un **agent** choisit lui-même l'outil adapté à la demande.

## Comment ça marche

```mermaid
flowchart LR
    PDF["PDF"] --> IDX["Découpage<br/>+ index hybride<br/>(FAISS + BM25)"]
    Q["Question"] --> AG["Agent Gemini<br/>(LangChain / LangGraph)"]
    AG --> T["Outils :<br/>recherche · fiche · vérification"]
    IDX -.-> T
    T --> GF["Garde-fous"]
    GF --> R["Réponse sourcée<br/>ou information absente"]
```

- **Recherche hybride** : par le sens (embeddings) et par mots-clés (BM25), pour retrouver le bon passage même quand la question est formulée autrement.
- **Garde-fous en code** : chaque citation est vérifiée mot pour mot dans le document, la page est calculée par le code, et les chiffres de la fiche doivent correspondre à leur preuve.
- **Évaluation automatique** : un jeu de questions test, dont certaines volontairement sans réponse, mesure les bonnes réponses, les refus et les inventions. Résultat : **aucune réponse inventée**, et la recherche hybride a fait passer les réponses correctes de 8/12 à 12/12.

## Stack

Python · LangChain · LangGraph · API Gemini · FAISS · BM25 · sentence-transformers · Pydantic · PyMuPDF · Streamlit

## Architecture du projet

```
docuguard/
├── config.py       # réglages : modèles, découpage, recherche, seuils
├── ingest.py       # lecture et nettoyage du PDF, découpage en chunks
├── index.py        # embeddings, FAISS, BM25 et recherche hybride
├── rag.py          # réponse sourcée et garde-fous
├── extract.py      # fiche de synthèse et vérification des chiffres
└── agent.py        # agent, outils et vérification finale
evaluation/
├── questions.json      # jeu de questions test
├── eval_retrieval.py   # évaluation de la recherche
└── eval_answers.py     # évaluation des réponses
app.py              # interface Streamlit
```

## Lancer en local

```bash
git clone https://github.com/Rokhaya8/DocuGuard.git
cd DocuGuard
python -m venv .venv
source .venv/Scripts/activate      # Mac/Linux : source .venv/bin/activate
pip install -r requirements.txt
```

Crée un fichier `.env` à partir de `.env.example` avec ta clé API Gemini (gratuite sur Google AI Studio), puis :

```bash
streamlit run app.py
```

## Limites

- PDF scannés et contenu des images non pris en charge.
- Mises en page complexes imparfaitement extraites.
- Démo sur l'offre gratuite de Gemini : n'envoyez pas de documents confidentiels.

## Auteure

Rokhaya — [LinkedIn](#) · [GitHub](https://github.com/Rokhaya8)
