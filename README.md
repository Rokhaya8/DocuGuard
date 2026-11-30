# DocuGuard

**Un agent IA qui analyse des documents métiers et ne répond qu'avec des informations sourcées.**

DocuGuard répond aux questions sur un document PDF en citant l'extrait exact utilisé et son numéro de page. Si l'information n'est pas dans le document, il répond « Information absente du document » au lieu d'inventer.

> 🚧 **Projet en cours de développement.** La feuille de route ci-dessous indique l'avancement.

---

## Pourquoi ce projet

Les LLM ont tendance à inventer des réponses plausibles (hallucinations). Dans un contexte professionnel (contrats, procédures, rapports), une réponse fausse mais convaincante est pire que pas de réponse.

DocuGuard est construit autour d'un principe simple : **ne répondre que si l'information est dans le document, et le prouver**. Chaque réponse est accompagnée de sa source, et la qualité du système est mesurée par une évaluation automatique.

## Fonctionnalités

| Fonctionnalité | Description |
| --- | --- |
| **Questions sourcées (RAG)** | Chaque réponse cite l'extrait exact du document et sa page. |
| **Garde-fous** | Refus explicite si l'information est absente, et vérification automatique que la citation existe mot pour mot dans le document. |
| **Extraction structurée** | Transformation du document en fiche JSON validée par un schéma Pydantic (points clés, risques, prérequis, actions), avec nouvel essai en cas d'erreur. |
| **Agent** | Le LLM choisit lui-même ses outils (recherche, extraction, vérification de citation) selon la question. |
| **Évaluation** | Jeu de questions test, dont certaines volontairement sans réponse, et score automatique : exactitude, citations valides, refus corrects, faux refus. |

### Exemple d'utilisation

| Question | Réponse attendue |
| --- | --- |
| « Quel est le délai de paiement ? » | « 30 jours après réception de la facture » + extrait cité + page |
| « Quel est le salaire du directeur ? » | « Information absente du document » |
| « Résume les principaux risques. » | Fiche structurée : points clés, risques, prérequis, actions |

## Architecture prévue

```mermaid
flowchart TD
    subgraph IDX["1. Indexation (une fois par document)"]
        A["PDF<br/>PyMuPDF"] --> B["Découpage en chunks<br/>LangChain text splitter"]
        B --> C["Embeddings<br/>sentence-transformers"]
        C --> D[("Index FAISS")]
    end

    subgraph Q["2. Question et réponse"]
        UI["Interface<br/>Streamlit / FastAPI"] -->|question| AG["Agent Gemini<br/>LangGraph"]
        AG --> R["Réponse sourcée<br/>ou « Information absente »"]
    end

    subgraph T["3. Outils de l'agent"]
        T1["rechercher_document<br/>question factuelle"]
        T2["extraire_structure<br/>synthèse JSON validée"]
        T3["verifier_citation<br/>contrôle mot pour mot"]
    end

    AG --> T1
    AG --> T2
    AG --> T3
    D -.->|passages pertinents| T1
```

**Fonctionnement :**

1. **Indexation** : le texte du PDF est extrait page par page, découpé en morceaux (chunks), puis chaque morceau est transformé en vecteur (embedding) et rangé dans un index FAISS.
2. **Recherche** : à chaque question, on retrouve les passages les plus proches par similarité cosinus.
3. **Génération** : Gemini répond uniquement à partir de ces passages, en citant sa source.
4. **Garde-fous** : trois niveaux de contrôle avant de répondre :
   - un seuil de similarité (aucun passage pertinent → refus, sans appeler le LLM) ;
   - la consigne donnée au LLM de refuser si la réponse n'est pas dans les extraits ;
   - une vérification en code que la citation existe mot pour mot dans le document.

## Stack technique

| Brique | Outil | Rôle |
| --- | --- | --- |
| Lecture des documents | PyMuPDF | Extraire le texte des PDF |
| Découpage | LangChain (text splitter) | Couper le texte en chunks |
| Embeddings | Hugging Face (sentence-transformers) | Transformer chaque chunk en vecteur |
| Recherche | FAISS | Retrouver les chunks les plus proches de la question |
| LLM | API Gemini | Répondre, extraire, raisonner |
| Sortie structurée | Pydantic | Définir et valider le schéma JSON |
| Agent | LangGraph | Laisser le LLM choisir ses outils |
| API | FastAPI | Exposer les fonctionnalités |
| Interface | Streamlit | Démo visuelle |
| Déploiement | Hugging Face Spaces | Démo en ligne |

## Structure prévue du dépôt

```
docuguard/
├── data/                  # PDF d'exemple
├── docuguard/
│   ├── config.py          # paramètres (modèles, taille des chunks, seuil)
│   ├── ingest.py          # PDF -> chunks -> index FAISS
│   ├── rag.py             # recherche + réponse sourcée + refus
│   ├── extract.py         # extraction structurée Pydantic
│   └── agent.py           # agent et ses outils
├── eval/
│   ├── questions.json     # jeu de questions test
│   └── run_eval.py        # calcul des scores
├── api.py                 # API FastAPI
├── app.py                 # interface Streamlit
├── requirements.txt
├── .env.example
└── README.md
```

## Feuille de route

- [ ] **Étape 0 — Environnement** : environnement virtuel, dépendances, configuration, clé API en variable d'environnement.
- [ ] **Étape 1 — RAG de base et garde-fous** : lecture du PDF, découpage, embeddings, index FAISS, réponse avec citation et page, refus « Information absente du document », vérification des citations.
- [ ] **Étape 2 — Extraction structurée** : schéma Pydantic, JSON validé, nouvel essai en cas d'erreur.
- [ ] **Étape 3 — Agent** : recherche, extraction et vérification transformées en outils, choix des outils par le LLM.
- [ ] **Étape 4 — Évaluation** : jeu de 20 questions (dont des questions sans réponse et des pièges) et score automatique.
- [ ] **Étape 5 — Mise en ligne** : API FastAPI, interface Streamlit, déploiement sur Hugging Face Spaces.

## Évaluation

*Résultats à venir (étape 4).*

| Mesure | Ce qu'elle vérifie | Score |
| --- | --- | --- |
| Exactitude | Questions avec réponse : la réponse contient l'information attendue | — |
| Citations valides | La citation existe mot pour mot dans le document | — |
| Refus corrects | Questions sans réponse : l'outil répond « Information absente » | — |
| Faux refus | Questions avec réponse : l'outil refuse à tort | — |

## Lancer le projet en local

*Instructions à venir (étape 5).*

## Limites connues

*À compléter au fil du projet.* Limites anticipées :

- PDF scannés non pris en charge (pas d'OCR).
- Tableaux et mises en page complexes imparfaitement extraits.
- Un seul document analysé à la fois.
- Évaluation sur un jeu de questions de petite taille.

## Auteur

Rokhaya — [LinkedIn](#) · [GitHub](#)
