"""Build and load the Moroccan legal knowledge graph into Neo4j."""

from __future__ import annotations

import argparse
import json
import os
import re
from collections import defaultdict
from pathlib import Path
from typing import Iterable


GRAPH_DIR = Path(__file__).resolve().parent
VALID_RELATIONS = GRAPH_DIR / "validation" / "relations_valides.jsonl"
PROJECT_ROOT = GRAPH_DIR.parent


def load_env_file(path: Path) -> None:
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, value = (part.strip() for part in line.split("=", 1))
        if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
            value = value[1:-1]
        os.environ.setdefault(name, value)


def read_jsonl(path: Path) -> list[dict]:
    with path.open("r", encoding="utf-8-sig") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def clean_id(value: str) -> str:
    value = re.sub(r"[^\w.-]+", "_", value, flags=re.UNICODE)
    return value.strip("_") or "unknown"


def law_id(law_name: str, source_file: str) -> tuple[str, str | None]:
    match = re.search(r"(?<!\d)(\d{2}\.\d{2})(?!\d)", law_name)
    if match:
        number = match.group(1)
        return f"loi_{number.replace('.', '_')}", number
    return f"loi_{clean_id(source_file or law_name)[:80]}", None


def article_id(law_key: str, article_number: str) -> str:
    return f"{law_key}_{clean_id(str(article_number))}"


def build_article_node_ids(articles: Iterable[dict]) -> dict[str, str]:
    grouped_ids: dict[str, list[str]] = defaultdict(list)
    base_ids: dict[str, str] = {}
    for article in articles:
        legacy_id = str(article["article_id"])
        law_name = str(article.get("law_name") or "").strip()
        source_file = str(article.get("source_file") or "").strip()
        law_key, _ = law_id(law_name, source_file)
        base_id = article_id(law_key, str(article.get("article_number") or ""))
        base_ids[legacy_id] = base_id
        grouped_ids[base_id].append(legacy_id)

    return {
        legacy_id: (
            base_id
            if len(grouped_ids[base_id]) == 1
            else f"{base_id}__{clean_id(legacy_id)}"
        )
        for legacy_id, base_id in base_ids.items()
    }


def ontology_entity_label(entity_type: str) -> tuple[str, str]:
    mapping = {
        "Institution": "Institution",
        "Organization": "Institution",
        "Acteur": "Acteur",
        "Role": "Acteur",
        "ConceptOuRegime": "ConceptOuRegime",
        "Concept": "ConceptOuRegime",
        "TexteJuridique": "TexteJuridique",
        "LegalInstrument": "TexteJuridique",
        "Condition": "ConditionOuDelai",
        "Sanction": "Sanction",
    }
    label = mapping.get(entity_type)
    if label:
        return label, entity_type
    return "Entity", entity_type


def constraints(tx) -> None:
    statements = (
        "CREATE CONSTRAINT texte_juridique_id IF NOT EXISTS "
        "FOR (n:TexteJuridique) REQUIRE n.id_texte IS UNIQUE",
        "CREATE CONSTRAINT article_id IF NOT EXISTS "
        "FOR (n:Article) REQUIRE n.id_article IS UNIQUE",
        "CREATE CONSTRAINT acteur_id IF NOT EXISTS "
        "FOR (n:Acteur) REQUIRE n.id_acteur IS UNIQUE",
        "CREATE CONSTRAINT institution_id IF NOT EXISTS "
        "FOR (n:Institution) REQUIRE n.id_institution IS UNIQUE",
        "CREATE CONSTRAINT concept_id IF NOT EXISTS "
        "FOR (n:ConceptOuRegime) REQUIRE n.id_concept IS UNIQUE",
        "CREATE CONSTRAINT entity_id IF NOT EXISTS "
        "FOR (n:Entity) REQUIRE n.id_entity IS UNIQUE",
        "CREATE CONSTRAINT condition_id IF NOT EXISTS "
        "FOR (n:ConditionOuDelai) REQUIRE n.id_condition IS UNIQUE",
        "CREATE CONSTRAINT sanction_id IF NOT EXISTS "
        "FOR (n:Sanction) REQUIRE n.id_sanction IS UNIQUE",
    )
    for statement in statements:
        tx.run(statement)


def reset_database(tx) -> None:
    tx.run("MATCH (n) DETACH DELETE n")


def load_laws_and_articles(tx, articles: Iterable[dict]) -> dict[str, str]:
    articles = list(articles)
    article_by_legacy_id: dict[str, str] = {}
    laws: dict[str, dict] = {}
    node_ids = build_article_node_ids(articles)

    for article in articles:
        law_name = str(article.get("law_name") or "").strip()
        source_file = str(article.get("source_file") or "").strip()
        key, number = law_id(law_name, source_file)
        laws.setdefault(
            key,
            {
                "id_texte": key,
                "numero": number,
                "titre_ar": law_name or source_file,
                "source_file": source_file,
            },
        )

    for law in laws.values():
        tx.run(
            """
            MERGE (law:TexteJuridique {id_texte: $id_texte})
            SET law.numero = $numero,
                law.titre_ar = $titre_ar,
                law.source_file = $source_file,
                law.type_texte = CASE
                    WHEN $titre_ar CONTAINS 'مرسوم' THEN 'مرسوم'
                    WHEN $titre_ar CONTAINS 'قرار' THEN 'قرار'
                    WHEN $titre_ar CONTAINS 'قانون تنظيم' THEN 'قانون تنظيمي'
                    WHEN $titre_ar CONTAINS 'ظهير شريف' THEN 'ظهير شريف'
                    ELSE 'قانون'
                END
            """,
            **law,
        )

    for article in articles:
        legacy_id = str(article["article_id"])
        law_name = str(article.get("law_name") or "").strip()
        source_file = str(article.get("source_file") or "").strip()
        law_key, _ = law_id(law_name, source_file)
        number = str(article.get("article_number") or "").strip()
        id_article = node_ids[legacy_id]
        article_by_legacy_id[legacy_id] = id_article
        designation = "الفصل" if "فصل" in str(article.get("text", "")[:40]) else "المادة"

        tx.run(
            """
            MERGE (a:Article {id_article: $id_article})
            SET a.numero = $numero,
                a.type_designation = $designation,
                a.texte_integral = $text,
                a.chunk_ids = $chunk_ids,
                a.legacy_article_id = $legacy_id,
                a.source_file = $source_file,
                a.law_name = $law_name
            WITH a
            MATCH (law:TexteJuridique {id_texte: $law_key})
            MERGE (law)-[:CONTIENT_ARTICLE]->(a)
            """,
            id_article=id_article,
            numero=number,
            designation=designation,
            text=str(article.get("text") or ""),
            chunk_ids=list(article.get("chunk_ids") or []),
            legacy_id=legacy_id,
            source_file=source_file,
            law_name=law_name,
            law_key=law_key,
        )

    return article_by_legacy_id


def load_entities_by_chunk(
    tx,
    entity_rows: Iterable[dict],
    articles: Iterable[dict],
    article_by_legacy_id: dict[str, str],
) -> int:
    article_id_by_chunk: dict[str, str] = {}
    for article in articles:
        id_article = article_by_legacy_id[str(article["article_id"])]
        for chunk_id in article.get("chunk_ids") or []:
            article_id_by_chunk[str(chunk_id)] = id_article

    total = 0
    for row in entity_rows:
        chunk_id = str(row.get("chunk_id") or "")
        id_article = article_id_by_chunk.get(chunk_id)
        if not id_article:
            continue
        for entity in row.get("entities") or []:
            mention = str(entity.get("mention") or "").strip()
            if not mention:
                continue
            source_type = str(entity.get("type") or "Entity")
            label, source_type = ontology_entity_label(source_type)
            entity_key = clean_id(f"{source_type}_{mention}")[:180]
            id_property = {
                "Acteur": "id_acteur",
                "Institution": "id_institution",
                "ConceptOuRegime": "id_concept",
                "TexteJuridique": "id_texte",
                "ConditionOuDelai": "id_condition",
                "Sanction": "id_sanction",
                "Entity": "id_entity",
            }[label]
            name_property = (
                "nom_ar"
                if label in {"Acteur", "Institution", "ConceptOuRegime", "TexteJuridique",
                            "ConditionOuDelai", "Sanction"}
                else "mention"
            )

            tx.run(
                f"""
                MERGE (entity:{label} {{{id_property}: $entity_key}})
                SET entity.{name_property} = CASE
                    WHEN entity.{name_property} IS NULL THEN $mention
                    ELSE entity.{name_property}
                END,
                    entity.source_type = $source_type
                WITH entity
                MATCH (article:Article {{id_article: $id_article}})
                MERGE (article)-[:MENTIONNE {{chunk_id: $chunk_id}}]->(entity)
                """,
                entity_key=entity_key,
                mention=mention,
                source_type=source_type,
                id_article=id_article,
                chunk_id=chunk_id,
            )
            total += 1
    return total


def load_valid_references(
    tx,
    relations: Iterable[dict],
    article_by_legacy_id: dict[str, str],
) -> int:
    total = 0
    for relation in relations:
        if relation.get("relation") != "RENVOIE_A":
            continue
        source_key = str(relation.get("sujet") or relation.get("article_id") or "")
        target_key = str(relation.get("cible_id") or "")
        source_id = article_by_legacy_id.get(source_key)
        target_id = article_by_legacy_id.get(target_key)
        if not source_id or not target_id:
            continue
        tx.run(
            """
            MATCH (source:Article {id_article: $source_id})
            MATCH (target:Article {id_article: $target_id})
            MERGE (source)-[ref:RENVOIE_A]->(target)
            SET ref.motif = $motif,
                ref.preuve = $preuve
            """,
            source_id=source_id,
            target_id=target_id,
            motif=str(relation.get("objet") or ""),
            preuve=str(relation.get("preuve") or ""),
        )
        total += 1
    return total


def main() -> int:
    parser = argparse.ArgumentParser(description="Construire le graphe Neo4j des textes juridiques.")
    parser.add_argument("--reset", action="store_true", help="Supprimer toutes les données avant l'import")
    parser.add_argument("--articles", type=Path, default=GRAPH_DIR / "articles.jsonl")
    parser.add_argument("--entities", type=Path, default=GRAPH_DIR / "entities_reprise.jsonl")
    parser.add_argument("--relations", type=Path, default=VALID_RELATIONS)
    args = parser.parse_args()

    try:
        from neo4j import GraphDatabase
        from neo4j.exceptions import AuthError, ServiceUnavailable
    except ImportError as error:
        raise SystemExit(
            "Dépendance neo4j manquante. Installez-la avec "
            "`python -m pip install -r knowledge_graph/requirements.txt`"
        ) from error

    load_env_file(PROJECT_ROOT / ".env")

    uri = os.environ.get("NEO4J_URI", "bolt://127.0.0.1:7687")
    user = os.environ.get("NEO4J_USER", "neo4j")
    password = os.environ.get("NEO4J_PASSWORD", "")
    database = os.environ.get("NEO4J_DATABASE", "neo4j")
    if not password:
        raise SystemExit(
            "Définissez NEO4J_PASSWORD, par exemple "
            '`$env:NEO4J_PASSWORD="..."` dans PowerShell.'
        )

    articles = read_jsonl(args.articles)
    entity_rows = read_jsonl(args.entities)
    relations = read_jsonl(args.relations)

    driver = GraphDatabase.driver(uri, auth=(user, password))
    try:
        try:
            driver.verify_connectivity()
        except ServiceUnavailable as error:
            raise SystemExit(
                f"Neo4j n'est pas accessible sur {uri}. "
                "Démarrez une base locale dans Neo4j Desktop et vérifiez le port 7687."
            ) from error
        except AuthError as error:
            raise SystemExit(
                "Connexion Neo4j refusée : NEO4J_PASSWORD est incorrect "
                "ou ne correspond pas à la base démarrée."
            ) from error
        with driver.session(database=database) as session:
            session.execute_write(constraints)
            if args.reset:
                session.execute_write(reset_database)

            article_map = session.execute_write(load_laws_and_articles, articles)
            entity_count = session.execute_write(
                load_entities_by_chunk,
                entity_rows,
                articles,
                article_map,
            )
            relation_count = session.execute_write(
                load_valid_references,
                relations,
                article_map,
            )

        print(
            f"Import terminé : {len(articles)} articles, "
            f"{entity_count} mentions d'entités, {relation_count} renvois."
        )
    finally:
        driver.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
