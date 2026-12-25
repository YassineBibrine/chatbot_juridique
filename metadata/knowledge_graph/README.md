# Préparation des métadonnées pour le Knowledge Graph

Ce dossier contient les livrables des **étapes 1 et 2 uniquement** : inventaire des sources et instantané de métadonnées normalisées. Les fichiers `chunks/*.jsonl` et les index du chatbot ne sont pas modifiés.

Régénérer les fichiers depuis la racine du dépôt :

```powershell
python scripts/prepare_kg_metadata.py
```

## Fichiers

- `source_inventory.csv` : une ligne par PDF avec chemin relatif, texte extrait associé, titre observé, empreinte SHA-256, type de document et numéro de Gazette observé s'il y a lieu.
- `chunk_source_inventory.csv` : une ligne par JSONL de chunks, ses références brutes, ses documents sources candidats et les instruments attribués ou laissés non résolus.
- `instrument_candidates.csv` : candidats d'instruments étayés par les titres, les en-têtes de corpus ou les affectations. Les titres génériques d'agrégats ne sont pas présentés comme des instruments.
- `normalized_chunks.jsonl` : copie non destructive des chunks. `metadata_raw` garde les valeurs originales ; `metadata_normalized` contient les valeurs transformées et des statuts de vérification.
- `normalization_report.md` : compteurs et limites de cette génération.

## Règles et sens des champs

- `DOC_*` : identifiant technique dérivé du chemin du PDF ; stable tant que le chemin ne change pas. Un lien fondé sur un manifeste ou un segment textuel reste un candidat de provenance.
- `LI_CAND_*` : identifiant **candidat**, jamais une identité juridique validée. Le suffixe `_DRAFT` distingue un titre qui indique explicitement un projet de loi.
- `source_type` distingue le texte juridique PDF, l'extrait de Gazette et le numéro complet de Gazette. Un numéro complet de Gazette n'est pas traité comme un instrument juridique unique.
- `official_gazette_number_candidate` : numéro lu dans l'en-tête d'un document de Gazette ou extrait; il ne désigne pas un numéro de loi.
- `article_number_raw` : libellé exact fourni par le chunk.
- `article_number_normalized_candidate` : chiffres ASCII, conversion d’un ordinal exact ou reconnaissance du libellé spécial « فريدة ». Les variantes inconnues sont conservées comme libellés et signalées.
- `article_number_key_candidate` : clé numérique uniquement si la normalisation est non ambiguë.
- `provision_type_candidate` : distinction étayée entre les articles (« المادة ») et les chapitres (« الفصل »); le texte 1.72.184 est numéroté par chapitres.
- `provision_id_candidate` : identifiant provisoire d'article ou de chapitre. Les numéros répétés entre parties différentes sont contextualisés à partir des champs de structure; une collision sans contexte reste sans identifiant.
- `article_id_candidate` : renseigné uniquement pour une disposition de type article, jamais pour un chapitre.
- `source_document_id_candidate` : PDF associé par texte extrait direct ou par manifeste/segment explicite. `source_document_link_status` précise le niveau de preuve; la référence à un corpus nettoyé n'est pas confondue avec le PDF.
- `source_document_page_scope_candidate` : portée de pages attribuée au document source par le manifeste, pas une page exacte du chunk.
- `source_reference_resolution_status` : indique si le chemin est exact, résolu par suffixe de chemin unique, par nom de fichier unique, ambigu ou non résolu. La résolution d'un chemin ne prouve pas l'identité de l'instrument.
- `page_start_candidate` / `page_end_candidate` : page issue des marqueurs exacts du corpus quand le texte du chunk y correspond, ou valeur brute candidate. `page_status` indique lequel.
- Les valeurs de titre/type/numéro issues des fichiers locaux restent des observations ou propositions. Aucune date, version ou qualification juridique n’est inventée.

Les champs `*_candidate` ne sont pas canoniques. `member_5.txt` est lié à la Gazette 7383, mais regroupe plusieurs instruments; l'identité juridique reste donc nulle pour ses chunks. Le corpus de l'annexe 97.15 est relié à la Gazette 7345 et décrit explicitement un projet, distinct de la loi finale. Ce dossier ne définit pas l’ontologie, n’extrait pas d’entités ou de relations et ne charge aucune base graphe.
