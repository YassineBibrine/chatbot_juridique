# Verdict de l'audit des chunks et métadonnées

## Verdict

Les 1 428 chunks sont intacts et leur provenance documentaire est maintenant attribuée. Les métadonnées restent toutefois **préparatoires** : les identités d'instrument, les libellés non numériques et les pages non localisables ne doivent pas être promus en données canoniques du graphe sans preuve supplémentaire.

Ce contrôle couvre uniquement l'inventaire des sources et la normalisation des métadonnées (étapes 1 et 2). Il ne construit ni ontologie, ni extraction d'entités/relations, ni base Neo4j.

## Vérifications effectuées

- Les 1 428 textes et leurs `metadata_raw` sont identiques aux JSONL d'origine.
- Les identifiants de chunks sont uniques; les champs obligatoires d'origine ne sont absents sur aucun chunk.
- Les 14 PDF ont un texte extrait associé.
- Les 1 428 références sources sont résolues vers un chemin local; les 779 chemins nettoyés historiques sont résolus par suffixe unique, les 649 autres par nom de fichier unique.
- Chaque chunk possède un `source_document_id_candidate`, fondé soit sur le texte extrait, soit sur un manifeste/segment explicite.
- Les quatre issues complètes des Gazettes 7383, 7345, 7469 et 7560 sont distinguées des instruments qu'elles contiennent. Le PDF du décret 2.08.702 est conservé comme extrait de Gazette 5746.
- `member_1_structured.txt` est segmenté en 109 dispositions du texte 1.72.184, 68 de la loi 09.08 et 118 de la loi 18.12.
- `member_2_clean.txt` est segmenté en 81 dispositions de la loi 18.12, 27 de la loi 19.12, 18 de la loi 51.99, 32 de la loi 60.17 et 126 de la loi 65.00.
- Les 109 dispositions du texte 1.72.184 sont qualifiées de chapitres (« الفصل »), et non d'articles.
- Les 49 chunks de l'annexe 97.15 sont associés aux pages 51–58 de la Gazette 7345 et restent explicitement liés à un projet, pas à la loi finale.

## Nulls conservés avec justification

| Champ normalisé | Valeurs nulles | Motif |
| --- | ---: | --- |
| `source_reference_relative_candidate` | 0 | Toutes les références ont été résolues localement. |
| `source_document_id_candidate` | 0 | Le PDF source est attribué pour chaque chunk. |
| `legal_instrument_id_candidate` | 151 | `member_5.txt` provient de la Gazette 7383, qui contient plusieurs instruments; aucune frontière fiable par chunk n'a été établie. |
| `article_number_key_candidate` | 31 | 28 libellés « المكرر » restent ambigus; les 3 libellés « فريدة » sont reconnus comme articles uniques, mais ne sont pas numériques. |
| `article_id_candidate` | 268 | 109 dispositions sont des chapitres, 151 n'ont pas d'instrument unique, 7 ont un libellé/numéro à examiner et 1 collision reste sans contexte structurel. |
| `page_start_candidate` / `page_end_candidate` | 730 chacun | Les manifestes donnent la portée du document pour ces chunks, mais pas une page individuelle vérifiée. |

Les statuts sont maintenant explicites plutôt que génériques : instrument non résolu dans un agrégat, numéro de disposition à examiner, chapitre plutôt qu'article, ou collision sans contexte. Les candidats restants ne sont pas des identités juridiques validées.

## Autres limites

- Une collision non contextualisée (article 19 dans `member_2_clean.txt`) reste sans identifiant candidat.
- Onze groupes de textes de chunks identiques ont été détectés (19 occurrences supplémentaires). Aucun chunk ni fichier n'a été fusionné ou supprimé.
- Les titres, versions consolidées et dates d'effet ne sont pas élevés au rang de faits canoniques par le seul nom local du fichier.

Les compteurs détaillés, statuts et règles de génération figurent dans [`metadata/knowledge_graph/normalization_report.md`](./metadata/knowledge_graph/normalization_report.md) et [`metadata/knowledge_graph/README.md`](./metadata/knowledge_graph/README.md).
