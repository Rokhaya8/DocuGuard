# DocuGuard

**Un agent IA qui répond à vos questions sur un document PDF en s'appuyant uniquement sur son contenu, pour des réponses fiables et toujours sourcées.**

🔗 **Démo en ligne** : _lien à venir_

---

## Pourquoi

Les LLM ont tendance à inventer des réponses plausibles. Sur un rapport, un cours ou un manuel, une réponse fausse mais convaincante est pire que pas de réponse.

DocuGuard part d'un principe simple : **ne rien affirmer qui ne soit prouvé par le document**. Chaque réponse s'appuie sur un extrait recopié mot pour mot, que le code vérifie avant de l'afficher. Si la preuve manque, DocuGuard le dit.

## Ce qu'il fait

| Demande                                                                                      | Ce que fait DocuGuard                                                                                                        |
| -------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------- |
| **Une question précise** : « Quel pourcentage des besoins humanitaires a été financé ? »     | Réponse + extrait exact + page : _35 %, « … les donateurs ont versé 16 milliards de dollars, soit 35 % … » (page 20 du PDF)_ |
| **Une question sans réponse dans le document** : « Combien de pays sont membres de l'ONU ? » | _Information absente du document_, même si le LLM connaît la réponse par ailleurs                                            |
| **Une fiche de synthèse**                                                                    | Résumé, points clés, chiffres clés, définitions et éléments à retenir, **chacun accompagné de sa preuve** et de sa page      |

Un **agent** choisit lui-même l'outil adapté à la demande : recherche dans le document, fiche de synthèse ou vérification d'une citation.

## Architecture

```mermaid
flowchart TD
    subgraph IDX["Indexation (une fois par document)"]
        A["PDF<br/>PyMuPDF + nettoyage"] --> B["Découpage en chunks<br/>800 caractères, chevauchement 120"]
        B --> C["Embeddings<br/>sentence-transformers multilingue"]
        B --> D["Index mots-clés<br/>BM25"]
        C --> E[("Index FAISS")]
    end

    subgraph Q["Réponse à une demande"]
        UI["Interface Streamlit"] --> AG["Agent Gemini<br/>LangChain + LangGraph"]
        AG --> T1["rechercher_document"]
        AG --> T2["extraire_fiche"]
        AG --> T3["verifier_citation"]
        T1 --> H["Recherche hybride<br/>FAISS + BM25, fusion RRF"]
        H --> G["Gemini + garde-fous"]
        AG --> V["Vérification finale<br/>des citations de la réponse"]
        V --> UI
    end

    E -.-> H
    D -.-> H
```

**Recherche hybride.** La recherche par le sens (embeddings) gère bien les reformulations ; la recherche par mots-clés (BM25) trouve les expressions exactes et ignore le bruit des pieds de page. Les deux classements sont fusionnés par rangs (_Reciprocal Rank Fusion_).

**Garde-fous**, du plus simple au plus strict :

1. **Seuil de similarité** : une question hors sujet est refusée sans appeler le LLM.
2. **Jugement du LLM** : sortie JSON imposée, avec un champ « réponse trouvée : oui / non ».
3. **Citation vérifiée en code** : l'extrait doit exister mot pour mot dans le document ; la page est calculée par le code, jamais par le LLM.
4. **Chiffres fidèles** (fiche) : chaque nombre d'un élément doit figurer dans sa preuve ; un nombre ne peut pas devenir un pourcentage.
5. **Vérification finale** : les citations de la réponse rédigée par l'agent sont revérifiées, et la fiche est affichée telle que le code l'a mise en forme, sans réécriture par le LLM.

## Résultats

### Évaluation automatique : rapport annuel de l'ONU 2026 (36 pages)

Jeu de test de 20 questions écrites à la main : 12 avec réponse, 6 sans réponse (dont certaines connues du LLM) et 2 questions pièges.

| Mesure                                  | Embeddings seuls | **Recherche hybride** |
| --------------------------------------- | ---------------- | --------------------- |
| Rappel@4 de la recherche                | 67 %             | **100 %**             |
| Réponses correctes                      | 8/12             | **12/12**             |
| Faux refus                              | 4/12             | **0/12**              |
| Réponses incorrectes                    | 0/12             | **0/12**              |
| Refus corrects (sans réponse et pièges) | 8/8              | **8/8**               |
| **Inventions**                          | **0/8**          | **0/8**               |

L'évaluation sépare la recherche et la génération. Elle a montré que les 4 erreurs de la première version venaient toutes de la recherche, ce qui a orienté la correction vers la recherche hybride.

### Test sur un second document : manuel de l'OMM sur les indices de sécheresse (52 pages)

Document de nature différente (manuel technique), sans aucun réglage spécifique, sur 7 questions : 5 réponses correctes, 1 incomplète, 1 faux refus, **0 invention**. Toutes les citations de la fiche de synthèse ont été vérifiées (15/15).

> Ces jeux de test restent petits. Le second document montre que la fiabilité tient (aucune invention), mais que la recherche peut encore manquer un passage lorsque de nombreuses sections se ressemblent.

## Stack technique

| Brique                          | Outil                                                           |
| ------------------------------- | --------------------------------------------------------------- |
| Lecture des PDF                 | PyMuPDF                                                         |
| Découpage                       | LangChain text splitters                                        |
| Embeddings                      | sentence-transformers (`paraphrase-multilingual-MiniLM-L12-v2`) |
| Recherche                       | FAISS + BM25 (`rank-bm25`), fusion RRF                          |
| LLM                             | API Gemini (`gemini-3.5-flash-lite`)                            |
| Sortie structurée et validation | Pydantic                                                        |
| Agent                           | LangChain (`create_agent`), exécuté par LangGraph               |
| Interface                       | Streamlit                                                       |

## Lancer le projet en local

```bash
git clone https://github.com/Rokhaya8/DocuGuard.git
cd DocuGuard
python -m venv .venv
source .venv/Scripts/activate      # Windows (Git Bash) ; sous Mac/Linux : source .venv/bin/activate
pip install -r requirements.txt
```

Copie `.env.example` en `.env` et renseigne ta clé API Gemini (gratuite sur Google AI Studio) :

```
GOOGLE_API_KEY=ta_cle_api_gemini
GEMINI_MODEL=gemini-3.5-flash-lite
```

Puis lance l'interface :

```bash
streamlit run app.py
```

Pour relancer l'évaluation, place un PDF dans `data/` et adapte les chemins de `evaluation/` :

```bash
python -m evaluation.eval_retrieval   # recherche seule, sans appel au LLM
python -m evaluation.eval_answers     # réponses complètes
```

## Structure du dépôt

```
docuguard/
├── config.py       # réglages : modèles, découpage, recherche, seuils
├── ingest.py       # lecture et nettoyage du PDF, découpage en chunks
├── index.py        # embeddings, FAISS, BM25 et recherche hybride
├── rag.py          # réponse sourcée et garde-fous
├── extract.py      # fiche de synthèse, validation et vérification des chiffres
└── agent.py        # agent, outils et vérification finale
evaluation/
├── questions.json      # jeu de test
├── eval_retrieval.py   # rappel@k de la recherche
├── eval_answers.py     # exactitude, faux refus, inventions
└── results/            # résultats datés de chaque évaluation
scripts/            # scripts d'exploration et de test
app.py              # interface Streamlit
```

Les documents de test ne sont pas inclus dans le dépôt, pour des raisons de droits d'auteur.

## Limites connues

- Les PDF scannés et le contenu des images (graphiques, infographies) ne sont pas pris en charge.
- Les mises en page complexes (magazine, encadrés) sont imparfaitement extraites, et les phrases à cheval sur deux pages sont coupées.
- Les citations indiquent le numéro de page du PDF, qui peut différer du numéro imprimé.
- La recherche peut manquer un passage quand de nombreuses sections se ressemblent (fiches de même structure).
- La fiche de synthèse privilégie le début des longs documents.
- Le garde-fou vérifie l'existence des preuves et la fidélité des chiffres, pas le sens complet de chaque reformulation.
- Démo sur l'offre gratuite de Gemini : les passages lus sont transmis à Google. **N'envoyez pas de documents confidentiels.**

## Auteure

Rokhaya — [LinkedIn](#) · [GitHub](https://github.com/Rokhaya8)
