# Ontologie et Modélisation du Knowledge Graph Juridique Marocain

**Responsable :** Aya  
**Objectif :** Structurer les textes juridiques marocains du corpus (Droit du travail, Sécurité sociale, AMO, Accidents du travail, Travail domestique, Droit de grève, Organisation judiciaire) sous forme d'un **graphe de connaissances** connecté aux chunks existants (`embeddings/chunks_metadata.jsonl`, ChromaDB et BM25).

---

## 1. Pourquoi un Knowledge Graph en plus du RAG Hybride ?

Dans nos tests précédents (`simple_chat_test_results.md` et `hybrid_test_results.md`), deux limites du RAG classique sont apparues :
1. **Les renvois inter-articles** : un article fait référence à un autre article ou à une autre loi (ex. le *Fasl 53* de la loi `02.24` renvoie à l'*Article 526* du Code du travail `65.99`, ou l'*Article 462* renvoie aux articles `440`, `442`, `446`, `455`…). Le RAG classique ne suit pas automatiquement ces liens.
2. **La confusion entre conditions, acteurs et délais** : par exemple sur l'*Article 365*, le modèle a inversé les délais `24h` (licenciement) et `72h` (départ volontaire), ou sur plusieurs lois qui partagent le même numéro d'article (ex. `الفصل 53` sur la retraite vs `المادة 53` sur l'indemnité de licenciement).

Le Knowledge Graph résout ces deux problèmes en modélisant explicitement les **entités**, leurs **attributs** et les **règles relationnelles** du domaine.

---

## 2. Conception de l'Ontologie

### 2.1 Les types d'entités (Nœuds du graphe)

On distingue **3 entités structurelles** (qui ancrent le graphe dans les documents officiels et les chunks) et **5 entités sémantiques** (qui capturent le sens juridique) :

| Catégorie | Type d'entité (Label) | Description | Exemples tirés du corpus |
| :--- | :--- | :--- | :--- |
| Structure | **`TexteJuridique`** | Loi, dahir, loi organique, décret ou arrêté | `القانون رقم 65.99` (مدونة الشغل)، `القانون رقم 02.24` (الضمان الاجتماعي)، `القانون التنظيمي رقم 97.15` (الإضراب)، `القانون رقم 65.00` (AMO)، `القانون رقم 38.15` |
| Structure | **`Division`** | Partie, titre, chapitre ou section regroupant des articles | `الجزء الأول: ميدان التطبيق`، `الباب السادس: راتب الشيخوخة`، `القسم الثالث: لجنة المقاولة` |
| Structure | **`Article`** | Unité juridique de référence (`المادة` ou `الفصل`), reliée aux `chunk_id` | `الفصل 53` (02.24)، `المادة 365` (65.99)، `المادة 33` (97.15) |
| Sémantique | **`Acteur`** | Personne, catégorie professionnelle ou autorité impliquée | `الأجير`، `المشغل`، `العاملة المنزلية`، `السائق المهني`، `مندوب الأجراء`، `النقابة`، `قاضي المستعجلات`، `ذوو الحقوق` |
| Sémantique | **`Institution`** | Organisme gestionnaire, juridiction ou instance consultative | `الصندوق الوطني للضمان الاجتماعي (CNSS)`، `الوكالة الوطنية للتأمين الصحي (ANAM)`، `المحكمة الابتدائية`، `مجلس المفاوضة الجماعية` |
| Sémantique | **`ConceptOuRegime`** | Droit, régime, contrat, prestation ou procédure juridique | `راتب الشيخوخة`، `راتب الزمانة`، `التأمين الإجباري الأساسي عن المرض`، `التعويض عن الفصل`، `حادثة الشغل`، `حق الإضراب`، `الحد الأدنى من الخدمة` |
| Sémantique | **`ConditionOuDelai`** | Seuil chiffré, durée, âge, délai légal ou quorum | `60 سنة`، `1320 يوما من التأمين`، `44 ساعة في الأسبوع`، `24 ساعة`، `72 ساعة`، `نصاب 3/4`، `48 ساعة` |
| Sémantique | **`Sanction`** | Amende, majoration, interdiction ou mesure judiciaire | `غرامة من 2000 إلى 5000 درهم`، `غرامة من 25.000 إلى 30.000 درهم`، `مضاعفة الغرامة في حالة العود`، `إغلاق مؤقت` |

---

### 2.2 Les attributs (Propriétés des nœuds et des relations)

Chaque type d'entité porte des attributs strictement typés :

- **`TexteJuridique`**
  - `id_texte` *(string, unique)* : ex. `"loi_02_24"`, `"loi_65_99"`, `"loi_org_97_15"`
  - `numero` *(string)* : ex. `"02.24"`, `"65.99"`, `"97.15"`, `"65.00"`, `"38.15"`
  - `type_texte` *(enum)* : `"ظهير شريف"` | `"قانون"` | `"قانون تنظيمي"` | `"مرسوم"` | `"قرار"`
  - `titre_ar` *(string)*, `titre_fr` *(string)*, `date_version` *(string)*, `source_file` *(string)*

- **`Division`**
  - `id_division` *(string, unique)*
  - `titre_ar` *(string)* : ex. `"الباب السادس: راتب الشيخوخة"`
  - `niveau` *(enum)* : `"جزء"` | `"قسم"` | `"باب"` | `"فرع"`

- **`Article`**
  - `id_article` *(string, unique)* : composé obligatoirement de `id_texte + "_" + numero` (ex. `"loi_02_24_53"`, `"loi_65_99_53"`)
  - `numero` *(string)* : ex. `"53"`, `"53 مكرر"`, `"16 المكرر مرتين"`, `"الأولى"`
  - `type_designation` *(enum)* : `"المادة"` | `"الفصل"`
  - `texte_integral` *(string)*
  - `chunk_ids` *(list[string])* : identifiants exacts dans `chunks_metadata.jsonl` / ChromaDB / BM25

- **`Acteur`**
  - `id_acteur` *(string, unique)*, `nom_ar` *(string)*, `nom_fr` *(string)*
  - `categorie` *(enum)* : `"travailleur"` | `"employeur"` | `"representant_syndical"` | `"organisme"` | `"autorite_judiciaire"` | `"ayant_droit"`

- **`Institution`**
  - `id_institution` *(string, unique)*, `nom_ar` *(string)*, `sigle` *(string, optionnel)*, `role` *(string)*

- **`ConceptOuRegime`**
  - `id_concept` *(string, unique)*, `nom_ar` *(string)*, `nom_fr` *(string)*
  - `domaine` *(enum)* : `"code_travail"` | `"securite_sociale"` | `"amo"` | `"accidents_travail"` | `"travail_domestique"` | `"greve"` | `"organisation_judiciaire"`

- **`ConditionOuDelai`**
  - `id_condition` *(string, unique)*, `libelle_ar` *(string)*
  - `valeur` *(float | string)* : ex. `1320`, `24`, `72`, `"3/4"`
  - `unite` *(enum)* : `"heures"` | `"jours"` | `"mois"` | `"ans"` | `"pourcentage"` | `"effectif"` | `"quorum"` | `"autre"`
  - `type_contrainte` *(enum)* : `"delai_paiement"` | `"delai_recours"` | `"delai_preavis"` | `"age"` | `"duree_cotisation"` | `"duree_travail"` | `"seuil_effectif"` | `"quorum"`

- **`Sanction`**
  - `id_sanction` *(string, unique)*, `type_sanction` *(enum)* : `"amende"` | `"majoration"` | `"suspension"` | `"interdiction"` | `"mesure_conservatoire"`
  - `montant_min` *(float, optionnel)*, `montant_max` *(float, optionnel)*, `devise` *(string, défaut `"MAD"`)*, `recidive_doublement` *(bool)*, `description_ar` *(string)*

---

### 2.3 Les règles du domaine (Relations et Contraintes)

#### A. Catalogue des relations orientées

| Relation | Source | Cible | Attributs de relation | Signification |
| :--- | :--- | :--- | :--- | :--- |
| **`CONTIENT_DIVISION`** | `TexteJuridique` | `Division` | `ordre` *(int)* | Rattache une partie/chapitre à sa loi |
| **`SOUS_DIVISION`** | `Division` | `Division` | `ordre` *(int)* | Modélise la hiérarchie (`القسم` → `الباب` → `الفرع`) |
| **`CONTIENT_ARTICLE`** | `TexteJuridique` ou `Division` | `Article` | `ordre` *(int)* | Rattache un article à son chapitre ou texte parent |
| **`RENVOIE_A`** | `Article` | `Article` | `motif` *(string)* | Capture les citations explicites entre articles (même ou autre loi) |
| **`MODIFIE_OU_COMPLETE`** | `Article` | `Article` | `type_action` (`"modifie"` \| `"complete"` \| `"abroge"`) | Trace les lois modificatives (ex. `member_5.txt` modifiant la loi `38.15`) |
| **`APPLIQUE_A`** | `Article` | `Acteur` | `role` (`"beneficiaire"` \| `"assujetti"` \| `"exclu"` \| `"responsable"`) | Précise qui est concerné ou exclu (ex. *exclu* pour `الفصل 3`) |
| **`REGIT`** | `Article` | `ConceptOuRegime` | `portee` *(string)* | Relie l'article au droit, régime ou procédure qu'il encadre |
| **`IMPOSE_CONDITION`** | `Article` | `ConditionOuDelai` | `declencheur` *(string)* | Lie chaque délai/seuil à sa condition exacte (ex. `"فصل عن الشغل"` vs `"مغادرة من تلقاء نفسه"`) |
| **`PREVOIT_SANCTION`** | `Article` | `Sanction` | `infraction` *(string)* | Relie une obligation violée à la sanction prévue |
| **`GERE_OU_CONTROLE`** | `Institution` | `ConceptOuRegime` | `mission` *(string)* | Indique quelle institution gère ou contrôle quel régime |

#### B. Règles d'intégrité et de cohérence du domaine

1. **Règle d'unicité des articles (Homonymie inter-lois)** : deux lois différentes peuvent contenir le même numéro d'article (ex. `الفصل 53` de la loi `02.24` vs `المادة 53` de la loi `65.99`). Un nœud `Article` **doit toujours** être identifié par `(id_texte, numero)` et **jamais** par `numero` seul.
2. **Règle d'ancrage RAG (`chunk_ids`)** : chaque nœud `Article` doit conserver la liste de ses `chunk_id` afin que le module GraphRAG puisse récupérer le texte exact dans ChromaDB/BM25 sans perte d'information.
3. **Règle d'association stricte Condition ↔ Déclencheur** : lorsqu'un article comporte plusieurs délais ou montants (comme l'Article 365 : `24h` et `72h`, ou l'Article 462 : `2000-5000 DH` et `10000-20000 DH`), chaque relation `IMPOSE_CONDITION` / `PREVOIT_SANCTION` doit porter l'attribut `declencheur` ou `infraction` pour empêcher le LLM de mélanger les conditions.
4. **Règle d'exclusion explicite** : pour les articles d'exemption ou d'incompatibilité (ex. `الفصل 3` de la loi `02.24` ou `المادة 33` de la loi `97.15`), la relation `APPLIQUE_A` doit préciser `role: "exclu"`.
5. **Règle de résolution des renvois** : si un nœud `Article` contient une référence externe non encore ingérée dans le graphe, le nœud cible peut être créé à l'état minimal (`stub: true`) pour préserver le lien sans bloquer l'import.

---

## 3. Modélisation du Graphe : Schéma Visuel

### 3.1 Schéma global de l'ontologie

```mermaid
flowchart LR
    T["TexteJuridique\n(id_texte, numero, titre_ar, type_texte)"]
    D["Division\n(id_division, titre_ar, niveau)"]
    A["Article\n(id_article, numero, type_designation, chunk_ids)"]
    AC["Acteur\n(id_acteur, nom_ar, categorie)"]
    IN["Institution\n(id_institution, nom_ar, sigle)"]
    C["ConceptOuRegime\n(id_concept, nom_ar, domaine)"]
    CD["ConditionOuDelai\n(id_condition, valeur, unite, type_contrainte)"]
    S["Sanction\n(id_sanction, type_sanction, montant_min, montant_max)"]

    T -->|"CONTIENT_DIVISION"| D
    T -->|"CONTIENT_ARTICLE"| A
    D -->|"SOUS_DIVISION"| D
    D -->|"CONTIENT_ARTICLE"| A

    A -->|"RENVOIE_A"| A
    A -->|"MODIFIE_OU_COMPLETE"| A

    A -->|"APPLIQUE_A (role)"| AC
    A -->|"REGIT"| C
    A -->|"IMPOSE_CONDITION (declencheur)"| CD
    A -->|"PREVOIT_SANCTION (infraction)"| S
    IN -->|"GERE_OU_CONTROLE"| C
```

### 3.2 Exemple concret instancié (tiré de vos fichiers `member_1`, `member_4` et `membre_6`)

```mermaid
flowchart TD
    L1["TexteJuridique: القانون رقم 02.24\n(الضمان الاجتماعي)"]
    D1["Division: الباب السادس\nراتب الشيخوخة"]
    A53["Article: الفصل 53\n(chunk: member_1_structured.txt-f0d4c9...)"]
    L2["TexteJuridique: القانون رقم 65.99\n(مدونة الشغل)"]
    A526["Article: المادة 526\n(مدونة الشغل)"]
    CNSS["Institution: الصندوق الوطني\nللضمان الاجتماعي (CNSS)"]
    RET["ConceptOuRegime:\nراتب الشيخوخة"]
    AGE["ConditionOuDelai:\n60 سنة (55 سنة لعمال المناجم)"]
    JOURS["ConditionOuDelai:\n1320 يوما من التأمين"]
    ASS["Acteur:\nالمؤمن له / عمال المناجم"]

    L1 -->|"CONTIENT_DIVISION"| D1
    D1 -->|"CONTIENT_ARTICLE"| A53
    L2 -->|"CONTIENT_ARTICLE"| A526
    A53 -->|"RENVOIE_A (استرداد الاشتراكات)"| A526
    A53 -->|"REGIT"| RET
    A53 -->|"IMPOSE_CONDITION (الشرط العادي)"| AGE
    A53 -->|"IMPOSE_CONDITION (مدة الاشتراك)"| JOURS
    A53 -->|"APPLIQUE_A (beneficiaire)"| ASS
    CNSS -->|"GERE_OU_CONTROLE"| RET
```

---

## 4. Guide d'utilisation pour l'équipe (implémentation Neo4j / NetworkX)

Ce modèle est directement prêt pour les étapes suivantes du projet (peuplement du graphe et requêtage GraphRAG) :

1. **Construction de la colonne vertébrale (déterministe, 0 erreur LLM)** :
   - Lire `embeddings/chunks_metadata.jsonl`.
   - Créer automatiquement tous les nœuds `TexteJuridique`, `Division` (`chapter`, `section`) et `Article` (`article_number` + `chunk_ids`).
   - Détecter par expressions régulières les liens `RENVOIE_A` (motifs `المادة X`, `الفصل Y`, `القانون رقم Z`).
2. **Enrichissement sémantique (LLM / extraction structurée)** :
   - Extraire pour chaque `Article` les nœuds `Acteur`, `Institution`, `ConceptOuRegime`, `ConditionOuDelai` et `Sanction` en validant la sortie contre `knowledge_graph/ontology_schema.json`.
3. **Exemple de contrainte Cypher (Neo4j) dérivée de l'ontologie** :

```cypher
CREATE CONSTRAINT article_unique IF NOT EXISTS
FOR (a:Article) REQUIRE a.id_article IS UNIQUE;

CREATE CONSTRAINT texte_unique IF NOT EXISTS
FOR (t:TexteJuridique) REQUIRE t.id_texte IS UNIQUE;
```

4. **Exemple de requête GraphRAG hybride** (retrouver un article + les articles auxquels il renvoie + ses conditions exactes) :

```cypher
MATCH (t:TexteJuridique)-[:CONTIENT_DIVISION*0..2]->()-[:CONTIENT_ARTICLE]->(a:Article)
WHERE a.id_article IN $retrieved_article_ids
OPTIONAL MATCH (a)-[r_cond:IMPOSE_CONDITION]->(cd:ConditionOuDelai)
OPTIONAL MATCH (a)-[:RENVOIE_A]->(ref:Article)
RETURN a.numero, t.numero AS loi,
       collect(DISTINCT {condition: cd.libelle_ar, declencheur: r_cond.declencheur}) AS conditions,
       collect(DISTINCT ref.id_article) AS articles_lies;
```
