# Graphe de connaissances juridique 

## Fichiers
- `articles.jsonl` : étape 4, articles reconstitués.
- `entites_reprise.jsonl`, étape 5 (à valider).
- `relations.jsonl` : étape 6, 
- `pipeline_relations.py` : extraction avec Ollama ; écrit dans `sortie_ollama/`.

Les fichiers livrés ont été produits par des règles et une lecture partielle, pas par ce script.

## Lancer
Placer `entities_reprise.jsonl` et les six fichiers de chunks dans ce dossier, puis :

    pip install -r requirements.txt
    python pipeline_relations.py entities_reprise.jsonl member_1_structured_chunks.jsonl member_2_clean_chunks.jsonl member_3_chunks.jsonl member_4_sample.jsonl member_5_chunks.jsonl membre_6_chunks.jsonl --model NOM_DU_MODELE --limit 20
