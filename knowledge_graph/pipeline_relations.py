#!/usr/bin/env python3
"""Etapes 4 à 6 (regroupement, entités, relations).  Usage:
  python pipeline_relations.py entities_reprise.jsonl m*_*chunks.jsonl member_4_sample.jsonl --model NOM_MODELE_OLLAMA
Passer les six fichiers de chunks (chunk_id, text, metadata, chunk_index, part_index).
Prérequis : pip install pydantic requests ; Ollama lancé en local.
"""
import argparse, collections, json, os, re, unicodedata
from typing import Literal
import requests
from pydantic import BaseModel, Field

TYPES = Literal["ADMINISTERS", "OBLIGES", "GRANTS_RIGHT", "BENEFITS_FROM",
                "SANCTIONS", "SUBJECT_TO", "PAYS", "NOTIFIES", "SUBMITS_TO", "REFERS_TO", "MEMBER_OF", "SUPERVISES"]

class Relation(BaseModel):
    subject_id: str
    relation: TYPES
    object_id: str
    evidence: str = Field(min_length=10)
    confidence: float = Field(ge=0, le=1)

class Result(BaseModel):
    relations: list[Relation]

ENT_TYPES = Literal["Role", "Organization", "Benefit", "Right", "Obligation",
                    "Procedure", "LegalInstrument", "Concept", "Condition", "Sanction"]

class Entity(BaseModel):
    mention: str = Field(min_length=2)
    canonical: str = Field(min_length=2)
    type: ENT_TYPES
    confidence: float = Field(ge=0, le=1)

class Entities(BaseModel):
    entities: list[Entity]

def read(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]

def normalize(s):  # version de traitement ; l'original est conservé à part
    s = unicodedata.normalize("NFKC", s)
    s = re.sub(r"[\u064B-\u065F\u0670\u0640]", "", s)
    return re.sub(r"\s+", " ", s).strip()

def build_articles(rows, chunks):
    ents_by = {r["chunk_id"]: r["entities"] for r in rows}
    groups, prev = collections.OrderedDict(), None
    for c in sorted(chunks.values(), key=lambda c: (c["metadata"]["source_file"], c["chunk_index"])):
        m = c["metadata"]
        base = (m["law_name"], m["source_file"], m.get("article_number"))
        cont = (prev and prev[0] == base and c["part_index"] == prev[2] + 1
                and c["chunk_index"] == prev[1] + 1)
        key = prev[3] if cont else base + (c["chunk_index"],)
        groups.setdefault(key, []).append({"chunk_id": c["chunk_id"], "part_index": c["part_index"],
                                           "entities": ents_by.get(c["chunk_id"], [])})
        prev = (base, c["chunk_index"], c["part_index"], key)
    texts = {k: c["text"] for k, c in chunks.items()}
    for i, ((law, src, num, _), parts) in enumerate(groups.items()):
        ids = [p["chunk_id"] for p in parts]
        missing = [c for c in ids if c not in texts]
        ents = {}
        for p in parts:
            for e in p["entities"]:
                k = (normalize(e["mention"]), e["type"])
                ent = ents.setdefault(k, {"id": f"A{i}_E{len(ents)}", "mention": e["mention"],
                        "canonical": k[0], "type": e["type"], "chunk_ids": []})
                if p["chunk_id"] not in ent["chunk_ids"]:
                    ent["chunk_ids"].append(p["chunk_id"])
        original = "\n".join(texts.get(c, "") for c in ids)
        yield {"article_id": f"A{i}", "law_name": law, "source_file": src,
               "article_number": num, "chunk_ids": ids, "missing_chunks": missing,
               "order_to_check": parts[0]["part_index"] != 1, "text": original,
               "text_normalized": normalize(original),
               "chunk_texts": {c: texts.get(c, "") for c in ids},
               "entities": list(ents.values())}

def llm(prompt, schema, model):
    r = requests.post("http://localhost:11434/api/chat", timeout=600, json={
        "model": model, "stream": False, "format": schema.model_json_schema(),
        "options": {"temperature": 0, "num_ctx": 16384},
        "messages": [{"role": "user", "content": prompt}]})
    r.raise_for_status()
    return schema.model_validate_json(r.json()["message"]["content"])

def extract_entities(article, model):
    prompt = ("Extrais toutes les entités juridiques de l'article : rôles, organismes, prestations, "
        "droits, obligations, procédures, instruments juridiques cités, concepts, conditions/délais, "
        "sanctions. mention = copie exacte du texte ; canonical = nom de référence en arabe.\n"
        f"ARTICLE:\n{article['text']}")
    found = {}
    for e in llm(prompt, Entities, model).entities:
        chunks = [c for c, t in article["chunk_texts"].items() if e.mention in t]
        if not chunks and e.mention not in article["text"]:
            continue  # mention absente du texte : rejetée
        found.setdefault((e.mention, e.type), {
            "id": f"{article['article_id']}_E{len(found)}", **e.model_dump(),
            "chunk_ids": chunks or article["chunk_ids"], "status": "a_valider"})
    return list(found.values())

def ask(article, model):
    ents = [{k: e[k] for k in ("id", "mention", "type")} for e in article["entities"]]
    prompt = ("Extrais uniquement les relations juridiques explicitement écrites dans l'article. "
        "Une simple cooccurrence n'est pas une relation. Utilise seulement les id fournis. "
        "Pour REFERS_TO, subject_id peut être l'id de l'article. "
        "evidence = copie exacte de la phrase de l'article. Sinon retourne une liste vide.\n"
        f"ID ARTICLE: {article['article_id']}\n"
        f"ENTITES: {json.dumps(ents, ensure_ascii=False)}\nARTICLE:\n{article['text']}")
    return llm(prompt, Result, model).relations

def check(article, rels):
    ids = {e["id"]: e for e in article["entities"]}
    own = article["article_id"]
    ids[own] = {"id": own, "type": "Article"}
    for r in rels:
        ev = normalize(r.evidence)
        ok = (r.subject_id in ids and r.object_id in ids and r.subject_id != r.object_id and r.object_id != own
              and (r.subject_id != own or r.relation == "REFERS_TO")
              and ev in article["text_normalized"])
        yield {"article_id": article["article_id"], "law_name": article["law_name"],
               "article_number": article["article_number"],
               "subject": ids.get(r.subject_id), "relation": r.relation,
               "object": ids.get(r.object_id), "evidence": r.evidence,
               "chunk_ids": [c for c, t in article["chunk_texts"].items() if ev in normalize(t)]
                            or article["chunk_ids"],
               "confidence": r.confidence, "status": "a_valider" if ok else "rejete"}

def main():
    p = argparse.ArgumentParser()
    p.add_argument("entities"); p.add_argument("chunks", nargs="+"); p.add_argument("--model", required=True)
    p.add_argument("--limit", type=int, help="tester sur N articles")
    a = p.parse_args()
    texts = {c["chunk_id"]: c for f in a.chunks for c in read(f)}
    os.makedirs("sortie_ollama", exist_ok=True)
    with open("sortie_ollama/articles.jsonl", "w", encoding="utf-8") as fa, \
         open("sortie_ollama/relations.jsonl", "w", encoding="utf-8") as fr, \
         open("sortie_ollama/erreurs.jsonl", "w", encoding="utf-8") as fe, \
         open("sortie_ollama/entites.jsonl", "w", encoding="utf-8") as fn:
        for art in list(build_articles(read(a.entities), texts))[:a.limit]:
            try:
                art["entities"] = extract_entities(art, a.model)  # remplace les anciennes entités
                for e in art["entities"]:
                    fn.write(json.dumps({**e, "article_id": art["article_id"],
                        "article_number": art["article_number"], "law_name": art["law_name"]},
                        ensure_ascii=False) + "\n")
                fa.write(json.dumps(art, ensure_ascii=False) + "\n")
                if art["missing_chunks"] or not art["entities"]:
                    continue
                for rel in check(art, ask(art, a.model)):
                    fr.write(json.dumps(rel, ensure_ascii=False) + "\n")
            except Exception as ex:
                fe.write(json.dumps({"article_id": art["article_id"], "error": str(ex)}) + "\n")
            for f in (fa, fn, fr, fe):
                f.flush()
    
if __name__ == "__main__":
    main()
