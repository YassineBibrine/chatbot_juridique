# Graphe de connaissances juridique 

## Fichiers
- `articles.jsonl` : étape 4, articles reconstitués.
- `entities_reprise.jsonl` : étape 5.
- `relations.jsonl` : étape 6, 
- `pipeline_relations.py` : extraction avec Ollama ; écrit dans `sortie_ollama/`.

Les fichiers livrés ont été produits par des règles et une lecture partielle, pas par ce script.

## Construire et charger Neo4j

Installer Neo4j Desktop ou démarrer une instance Neo4j locale. Puis :

```powershell
python -m pip install -r knowledge_graph/requirements.txt
$env:NEO4J_URI="bolt://localhost:7687"
$env:NEO4J_USER="neo4j"
$env:NEO4J_PASSWORD="votre_mot_de_passe"
python knowledge_graph/load_to_neo4j.py --reset
```

Le chargeur crée les contraintes d'unicité, importe les lois, les articles et leurs `chunk_ids`, les entités présentes dans `entities_reprise.jsonl`, puis les renvois validés dans `relations_valides.jsonl`.

Les exemples de requêtes Cypher sont disponibles dans [queries.cypher](queries.cypher).

## Partager le projet avec l'équipe

La base Neo4j créée avec Neo4j Desktop reste locale à l'ordinateur où elle a été créée. Elle n'est pas publiée sur GitHub et il ne faut pas y ajouter les fichiers internes de la base ni le mot de passe.

Les autres membres peuvent reconstruire leur propre base locale à partir des fichiers du dépôt :

1. Cloner le dépôt GitHub et installer Neo4j Desktop.
2. Créer et démarrer une base locale. Chaque personne choisit son propre mot de passe.
3. Depuis la racine du dépôt, installer les dépendances et lancer le chargeur :

```powershell
python -m pip install -r knowledge_graph/requirements.txt
$env:NEO4J_URI="bolt://127.0.0.1:7687"
$env:NEO4J_USER="neo4j"
$env:NEO4J_PASSWORD="votre_mot_de_passe_local"
$env:NEO4J_DATABASE="neo4j"
python knowledge_graph/load_to_neo4j.py --reset
```

Le chargeur recrée le graphe sur leur machine à partir de `articles.jsonl`, `entities_reprise.jsonl` et `validation/relations_valides.jsonl`. Ne lancez `--reset` que si vous acceptez de vider les données de la base locale avant le rechargement. Pour travailler tous sur une seule base, il faut héberger Neo4j sur un serveur ou dans le cloud et partager les accès séparément, de manière sécurisée.

## Lancer
Placer `entities_reprise.jsonl` et les six fichiers de chunks dans ce dossier, puis :

    pip install -r requirements.txt
    python pipeline_relations.py entities_reprise.jsonl member_1_structured_chunks.jsonl member_2_clean_chunks.jsonl member_3_chunks.jsonl member_4_sample.jsonl member_5_chunks.jsonl membre_6_chunks.jsonl --model NOM_DU_MODELE --limit 20
