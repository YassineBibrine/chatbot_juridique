import json, csv, re, random, collections, pathlib

ICI = pathlib.Path(__file__).resolve().parent   # dossier validation/
RACINE = ICI.parent                             # racine du dépôt

def lire(f):
    with open(RACINE / f, encoding="utf-8-sig") as h:
        return [json.loads(l) for l in h if l.strip()]

def ecrire(f, lignes, champs):
    with open(ICI / f, "w", encoding="utf-8-sig", newline="") as h:
        w = csv.DictWriter(h, champs, delimiter=";", extrasaction="ignore")
        w.writeheader(); w.writerows(lignes)

def norm(s):
    s = re.sub("[\u064B-\u065F\u0670\u0640]", "", s)          # voyelles et tatweel
    s = re.sub("[أإآ]", "ا", s).replace("ى", "ي")
    return " ".join(s.split())

articles = lire("articles.jsonl")
par_id = {a["article_id"]: a for a in articles}
index, texte_de, vus_num = collections.defaultdict(list), {}, {}
segment = collections.Counter()
for a in articles:
    loi, num = a["law_name"], str(a["article_number"]).strip()
    groupe = loi if loi.startswith("65.99") else (a["source_file"], loi)   # 65.99 est réparti sur 2 fichiers
    # un nouveau texte commence quand la numérotation repart à 1
    if num in ("1", "الأولى", "فريدة") and vus_num.get(groupe):
        segment[groupe] += 1; vus_num[groupe] = set()
    vus_num.setdefault(groupe, set()).add(num)
    texte_de[a["article_id"]] = (groupe, segment[groupe])
    index[(texte_de[a["article_id"]], num)].append(a["article_id"])
numero_loi = {}
for a in articles:
    m = re.match(r"(\d+\.\d+)_", a["law_name"]) or re.search(r"القانون رقم (\d+\.\d+)", a["law_name"])
    if m: numero_loi[m.group(1)] = texte_de[a["article_id"]]

def cle_entite(s):   # ignore l'article défini, la ponctuation et ة/ه
    s = re.sub(r"[^\w\s]", "", norm(s)).replace("ة", "ه")
    return " ".join(re.sub(r"^(و|ف|ب|ك)?(ال|لل)", "", w) for w in s.split())

SYNONYMES = {
    "السلطة الحكومية المكلفة بالتشغيل": "السلطة الحكومية المكلفة بالشغل",
    "الوزير المكلف بالشغل": "السلطة الحكومية المكلفة بالشغل",
    "المجلس الإداري": "مجلس الإدارة", "المشغلين": "المشغل", "المقاولات": "المقاولة",
    "المؤسسات": "المؤسسة", "الأجراء": "الأجير", "الأطباء": "طبيب", "أطباء الشغل": "طبيب الشغل",
    "الجمعيات": "الجمعية", "اتفاقيات شغل جماعية": "اتفاقية الشغل الجماعية",
    "الجهة الداعية للإضراب": "الجهة الداعية إلى الإضراب",
    "القانون رقم 65.99 المتعلق بمدونة الشغل": "القانون رقم 65.99",
}

def corriger_type(t, nom):
    n = norm(nom)
    if re.match(r"(و|ب)?(ال)?(قانون|ظهير|مرسوم|نص تنظيمي|نصوص|تشريع|جريدة|نظام الداخلي)", n):
        return "TexteJuridique"
    if re.match(r"(ال)?(مشغل|مشغلين|اجير|اجراء|عامل المنزلي|مصاب|طبيب)(?!\w)", n):
        return "Acteur"
    return t

# 1. Résolution des entités (les variantes orthographiques sont fusionnées)
formes = collections.defaultdict(collections.Counter)
for bloc in lire("entities_reprise.jsonl"):
    for e in bloc["entities"]:
        nom = SYNONYMES.get(e["mention"], e["mention"])
        formes[(corriger_type(e["type"], nom), cle_entite(nom))][e["mention"]] += 1
entites = [{"type": t, "nom": c.most_common(1)[0][0], "occurrences": sum(c.values()),
            "variantes": " | ".join(c)} for (t, _), c in sorted(formes.items())]
ecrire("entites_resolues.csv", entites, ["type", "nom", "occurrences", "variantes"])

# 2. Validation des relations
NOMS = {"REFERS_TO": "RENVOIE_A", "ADMINISTERS": "GERE_OU_CONTROLE"}
TYPES = {"Concept": "ConceptOuRegime"}
with open(RACINE / "ontology_schema.json", encoding="utf-8-sig") as h:
    schema = {r["name"]: r for r in json.load(h)["relationship_types"]}
liste = lambda v: v if isinstance(v, list) else [v]

valides, revoir, rejetees, vus = [], [], [], set()
for r in lire("relations.jsonl"):
    s, o, art = r["subject"], r["object"], par_id.get(r["article_id"])
    nom = NOMS.get(r["relation"], r["relation"])
    ligne = {"article_id": r["article_id"], "loi": r["law_name"], "article": r["article_number"],
             "sujet": s.get("mention", s["id"]), "relation": nom, "objet": o["mention"],
             "cible_id": "", "preuve": r["evidence"]}
    def classer(liste_, raison):
        liste_.append({**ligne, "raison": raison})
    if not art or norm(r["evidence"]) not in norm(art["text"]):
        classer(rejetees, "preuve introuvable dans l'article"); continue
    if nom not in schema:
        classer(revoir, "relation absente de l'ontologie (voir Aya)"); continue
    if nom == "RENVOIE_A":
        m = re.fullmatch(r"(?:الفصل|المادة) (\d+)", norm(o["mention"]).replace("الماده", "المادة"))
        if not m:
            classer(revoir, "renvoi vers un texte ou mention non simple"); continue
        texte, preuve = norm(art["text"]), norm(r["evidence"])
        suite = texte[texte.find(preuve) + len(preuve):][:40]
        avant = texte[:texte.find(preuve) + len(preuve)][-120:]
        if re.search(r"تم (تغيير|تتميم|نسخ|تعديل|احلال|اضافة)", avant):
            classer(rejetees, "note de modification, pas un renvoi"); continue
        if re.match(r"\s*(المكرر|مكرر)", suite):
            classer(revoir, "article bis"); continue
        portee = texte_de[r["article_id"]]
        if re.match(r"\s*من (ال)?(قانون|ظهير|مرسوم|مدونة|مجموعة)", suite):
            n = re.match(r"\s*من (?:القانون|قانون) (?:التنظيمي )?رقم (\d+\.\d+)", suite)
            if not n or n.group(1) not in numero_loi:
                classer(revoir, "renvoi vers un texte absent du corpus ou non identifié"); continue
            portee = numero_loi[n.group(1)]
        cibles = index.get((portee, m.group(1)), [])
        if len(cibles) != 1:
            classer(revoir, "cible introuvable" if not cibles else "plusieurs cibles possibles"); continue
        if cibles[0] == r["article_id"]:
            classer(rejetees, "boucle"); continue
        ligne["cible_id"] = cibles[0]
    else:
        types = [TYPES.get(x["type"], x["type"]) for x in (s, o)]
        regle = schema[nom]
        if types[0] not in liste(regle["source"]) or types[1] not in liste(regle["target"]):
            classer(rejetees, "types contraires à l'ontologie"); continue
    cle = (ligne["sujet"], nom, ligne["cible_id"] or ligne["objet"])
    if cle not in vus:
        vus.add(cle); classer(valides, "")

champs = ["article_id", "loi", "article", "sujet", "relation", "objet", "cible_id", "preuve", "raison"]
ecrire("relations_valides.csv", valides, champs)
ecrire("a_revoir.csv", revoir, champs)
ecrire("rejetees.csv", rejetees, champs)
champs_jsonl = champs[:-1]
with open(ICI / "relations_valides.jsonl", "w", encoding="utf-8") as h:
    for x in valides:
        h.write(json.dumps({k: x[k] for k in champs_jsonl}, ensure_ascii=False) + "\n")
print("Entités :", sum(e["occurrences"] for e in entites), "mentions ->", len(entites), "uniques")
print("Valides :", len(valides), "| À revoir :", len(revoir), "| Rejetées :", len(rejetees))
for k, n in collections.Counter(x["raison"] for x in revoir + rejetees).most_common():
    print(" ", n, k)
