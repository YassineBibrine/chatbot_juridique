# Groupe 3 – Retrieval et tests (Personne 6)

## Fichiers
- `retriever.py` : module réutilisable (`Retriever.retrieve(question, k, filters)`), backends ChromaDB et FAISS.
- `evaluate.py` : calcule Hit@K, Recall@K, Precision@K, MRR pour plusieurs K, le détail par question et génère le rapport `.md`.
- `test_set.json` : 29 questions (26 avec sources attendues, 3 hors corpus). Une source attendue = `source_file` + `article_number`, et si besoin `text_contains` (extrait du texte) pour les numéros d'article en double.
- `RAPPORT_RETRIEVAL.md` : rapport final (résultats, exemples, analyse, recommandations, limites).
- `requirements.txt` : bibliothèques à installer.

## Configuration (d'après les fichiers du Groupe 2)
- Modèle : `BAAI/bge-m3` (1024 dimensions, vecteurs normalisés, pas de préfixe de requête)
- Base : ChromaDB `vector_store/chroma_db`, collection `code_travail_bge_m3`, métrique cosinus, 1428 chunks
- Métadonnées : source_file, source_reference, document_title, law_name, article_number, chapter, section, language, page_range

## Installation
    pip install -r requirements.txt

## Utilisation
Depuis le dossier `Retrieval_et_Tests`, avec `vector_store` dans le dossier au-dessus :

    python evaluate.py --test-set test_set.json --ks 1 3 5 10 --out retrieval_report --db ..\vector_store\chroma_db

Recherche d'une seule question (sous Windows, les caractères arabes tapés dans PowerShell peuvent être abîmés : préférer `evaluate.py` ou un script Python) :

    python retriever.py "question" -k 5 --db ..\vector_store\chroma_db

En Python :

    from retriever import Retriever, RetrievalConfig
    r = Retriever(RetrievalConfig(db_path="../vector_store/chroma_db"))
    for hit in r.retrieve("ما هي مدة الشغل العادية في الأسبوع؟", k=3):
        print(hit.rank, hit.score, hit.source_ref)

## Remarques sur les données (à transmettre au Groupe 1 / 2)
- Le numéro d'article n'est pas unique : 161 couples (fichier, numéro) sur 1077 apparaissent plusieurs fois avec des lois différentes (surtout `member_1`, `member_2`, `member_5`).
- 284 chunks (`member_2_clean.txt`) ont `law_name` = `document_title` = nom de fichier, pas le nom de la loi ; `member_1_structured.txt` a le même `law_name` pour plusieurs lois.
- `page_range` est vide pour 779 chunks et vaut la plage du document entier pour les autres : inutilisable pour citer une page.
- Certains `article_number` sont en lettres arabes (« الأولى », « الخامسة »…) ou « 16 المكرر ثلاث مرات ».
- 11 textes sont dupliqués (30 chunks, souvent entre member_1 et member_5) : ils créent des résultats redondants dans le top-K.
- 48 chunks font moins de 80 caractères.
