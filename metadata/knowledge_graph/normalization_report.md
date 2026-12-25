# Inventaire et normalisation des métadonnées — étapes 1 et 2

Généré par `python scripts/prepare_kg_metadata.py`.

## Périmètre

Cette livraison couvre uniquement l'inventaire des sources et la préparation d'une copie normalisée des métadonnées. Les fichiers originaux sous `chunks/` ne sont pas modifiés. Aucun nœud sémantique, aucune relation juridique, aucune ontologie et aucune base Neo4j ne sont construits ici.

## Inventaire mesuré

- PDF inventoriés : 14
- PDF avec texte extrait trouvé : 14
- Numéros de Gazette identifiés pour des issues complètes : 4
- Extraits de Gazette avec numéro candidat : 1
- Fichiers JSONL de chunks inventoriés : 6
- Chunks copiés dans l'instantané normalisé : 1428
- Groupes d'identifiants de disposition candidats bloqués par des collisions/non-séquences : 1 (1 chunks)
- Chunks dont la page est localisée par les marqueurs du corpus nettoyé : 49
- Chunks sans instrument candidat : 151
- Chunks agrégés sans segment source attribuable par correspondance textuelle : 0
- Groupes de PDF de hash identique : 0
- Identifiants de chunk dupliqués : 0
- Groupes de textes de chunk identiques : 11 (19 occurrences supplémentaires)

## Contrôles de normalisation

- Valeurs de numéro de disposition : {'normalized_digits': 1302, 'normalized_known_ordinal': 95, 'recognized_special_unique_article': 3, 'repeated_article_needs_review': 28}
- Statuts des identifiants d'article : {'article_number_needs_review': 7, 'candidate_unique_part_sequence': 1160, 'instrument_unresolved': 151, 'provision_type_is_chapter': 109, 'repeated_or_nonsequential_article_label_needs_review': 1}
- Statuts des identifiants de disposition : {'candidate_unique_part_sequence': 1256, 'instrument_unresolved': 151, 'provision_number_needs_review': 20, 'repeated_unscoped_provision_label_needs_review': 1}
- Résolution des références source : {'resolved_by_unique_basename': 649, 'resolved_by_unique_path_suffix': 779}
- Champs obligatoires absents des métadonnées d'origine : {}
- Valeurs nulles restantes par champ : {'source_reference_relative_candidate': 0, 'source_document_id_candidate': 0, 'legal_instrument_id_candidate': 151, 'article_number_key_candidate': 31, 'article_id_candidate': 268, 'page_start_candidate': 730, 'page_end_candidate': 730}

Les liens `DOC_*` sont des candidats de provenance documentaire : les liens issus des manifestes sont distingués des références exactes au texte extrait. Les identifiants `LI_CAND_*` restent candidats et ne constituent pas des identités juridiques validées.

Les numéros arabes écrits en chiffres sont convertis en chiffres ASCII. Les formes ordinales explicitement listées sont converties en numéro candidat. « فريدة » est reconnue comme libellé spécial d'article unique, sans être convertie en numéro numérique. Les formes « المكرر » avec occurrence et les autres variantes ambiguës restent sans clé numérique.

Les pages 51–58 de l'annexe 97.15 sont associées à la Gazette 7345 et leur page est calculée à partir des marqueurs `SOURCE`. Les portées de pages des manifestes pour les autres corpus décrivent la source affectée, pas la page exacte de chaque chunk. Une plage comme `1-108` reste une portée non vérifiée.

## Fichiers produits

- `source_inventory.csv` : inventaire des PDF, texte associé, titres observés, empreinte et candidats d'identité.
- `chunk_source_inventory.csv` : fichiers JSONL, références brutes, documents sources candidats et résolution de provenance.
- `instrument_candidates.csv` : catalogue des candidats effectivement étayés, sans fusion juridique définitive.
- `normalized_chunks.jsonl` : copie des chunks avec `metadata_raw` intact et `metadata_normalized` séparé.
- `README.md` : dictionnaire des champs et règles de traitement.

## Incertitudes conservées

- `member_5.txt` est relié à la Gazette 7383 par le manifeste, mais ses 151 chunks traversent plusieurs instruments; aucun instrument unique n'est attribué.
- Collisions de numéros de disposition bloquées : chunks/member_2_clean.chunks.jsonl: 1 groupes/1 chunks. Les identifiants qui se répètent dans des parties distinctes sont séparés par leur contexte structurel observé.
- Les formes « المكرر » avec occurrence (28 chunks), les identifiants article sans instrument candidat et les pages individuelles non localisables restent sans clé canonique.
- Les 109 dispositions du texte 1.72.184 sont des chapitres (« الفصل »), pas des articles; leurs candidats sont conservés comme `provision_id_candidate`.
- Les versions consolidées et dates d'effet ne sont pas interprétées au-delà des preuves disponibles.
- Les doublons potentiels sont signalés; aucun fichier ni chunk n'est fusionné ou supprimé automatiquement.
