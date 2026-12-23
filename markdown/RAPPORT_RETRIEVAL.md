# Rapport de test du retrieval – Groupe 3

Chatbot RAG juridique (droit du travail et sécurité sociale, corpus en arabe)

## 1. Configuration testée

| Élément | Valeur |
|---|---|
| Modèle d'embedding | `BAAI/bge-m3` (1024 dimensions, vecteurs normalisés, sans préfixe de requête) |
| Base vectorielle | ChromaDB, collection `code_travail_bge_m3`, métrique cosinus |
| Corpus | 1428 chunks, 6 fichiers sources, langue : arabe |
| Jeu de test | 26 questions avec sources attendues + 3 questions hors corpus |
| Contenu du jeu de test | questions précises, en langage courant, à plusieurs articles (2), sur d'autres lois (travail domestique, sécurité sociale) et 1 question en français |
| Critère de réussite | un chunk retourné correspond à (fichier source + numéro d'article) attendu ; pour les numéros d'article qui existent dans plusieurs lois d'un même fichier, on vérifie aussi un extrait du texte (`text_contains`) |
| Code | `scripts/retriever.py`, `scripts/evaluate.py`, `Retrieval_et_Tests/test_set.json` |

## 2. Résultats

| K | Hit@K | Recall@K | Precision@K | MRR |
|---|---|---|---|---|
| 1 | 88 % | 84 % | 88 % | 0,88 |
| 3 | 100 % | 100 % | 37 % | 0,94 |
| 5 | 100 % | 100 % | 22 % | 0,94 |
| 10 | 100 % | 100 % | 11 % | 0,94 |

- **Hit@1 = 88 %** : pour 23 questions sur 26, la source attendue est classée première.
- **Hit@3 = Recall@3 = 100 %** : toutes les sources attendues sont dans les 3 premiers résultats, y compris pour les questions à plusieurs articles (Q10 : 3 articles, Q11 : 2 articles).
- **Precision@K diminue quand K augmente** : c'est normal, car chaque question n'a que 1 à 3 articles pertinents. Passer de K = 3 à K = 10 ne retrouve aucune source de plus.
- Aucune question n'a échoué : il n'y a pas de source attendue absente du top-10.
- Les **3 seules questions** où la source attendue n'est pas en rang 1 sont **Q03, Q13 et Q15**. Toutes les autres sont en rang 1, y compris la question en français (Q27), les questions sur la loi du travail domestique (Q23, Q24), pourtant en concurrence avec des articles du Code du travail, et les questions de sécurité sociale Q25 et Q26.

## 3. Exemples de bons résultats

**Q04 – « كم مرة في الشهر يجب أداء الأجر للعمال؟ »** (combien de fois par mois le salaire doit-il être versé ?)
Le bon article (Art. 363, `member_4`) est en rang 1 avec un score de 0,755. Le deuxième résultat (Art. 377, pourboires) a un score nettement plus bas (0,669).

**Q02 – « ما هي مدة الشغل العادية في الأسبوع؟ »** (durée normale du travail par semaine)
Art. 184 en rang 1, score 0,738 (écart de 0,10 avec le deuxième résultat). L'article contient la réponse (44 heures par semaine). La même question posée **en français** (Q27) retrouve aussi l'article attendu en rang 1 : le modèle comprend une question en français sur un corpus arabe.

**Q01 – « ما هو مبلغ التعويض عن الفصل؟ »** (montant de l'indemnité de licenciement)
Art. 53 en rang 1 (score 0,675). Les articles voisins retournés (Art. 55 sur la période de référence du salaire, Art. 350 sur la prime d'ancienneté) sont liés au sujet, donc utiles comme contexte.

## 4. Exemples de résultats imparfaits

**Q03 – « كم عدد مندوبي الأجراء حسب عدد الأجراء؟ »** (nombre de délégués du personnel selon l'effectif)
L'article attendu (Art. 433) est en **rang 2** (0,666), derrière l'Art. 66 (0,683), qui parle du licenciement économique et qui mentionne aussi les délégués du personnel et un seuil de dix salariés. L'écart est très faible (0,017) : le modèle confond « article qui mentionne les délégués » et « article qui fixe leur nombre ».

**Q13 – « كيف يحتسب التعويض عن الساعات الإضافية في نظام الضمان الاجتماعي؟ »** (calcul de l'indemnité pour heures supplémentaires dans le régime de sécurité sociale)
L'article attendu (Art. 75 de la loi sur la sécurité sociale) est en **rang 3** (0,679). Les rangs 1 et 2 sont l'Art. 198 et l'Art. 202 du Code du travail, qui traitent aussi des heures supplémentaires. L'Art. 75 renvoie lui-même à l'Art. 202 : les résultats du Code du travail sont donc proches de la bonne réponse, mais pas de la loi demandée. Le mot « الضمان الاجتماعي » dans la question n'a pas suffi à faire passer la loi sur la sécurité sociale en premier.

**Q15 – « ما هي الأخطاء الجسيمة التي يمكن أن تؤدي إلى فصل الأجير؟ »** (quelles fautes graves peuvent justifier le licenciement du salarié ?)
L'article attendu (Art. 39, fautes graves commises par le **salarié**) est en **rang 2** (0,666), derrière l'Art. 40 (0,672), qui décrit les fautes graves commises par l'**employeur** envers le salarié. Les deux articles ont presque les mêmes mots, mais le sens est inversé : le modèle ne distingue pas qui commet la faute. Un résultat de ce type est dangereux pour un chatbot juridique, car il peut donner la règle inverse. Le troisième résultat (Art. 61, licenciement sans préavis en cas de faute grave) est lié à la question.

**Résultats parasites d'une autre loi.** Dans Q01 (rang 4) et Q02 (rang 5) apparaissent des articles de `member_2_clean` (travailleurs domestiques) qui traitent du même sujet pour un autre régime. Ils sont sémantiquement proches mais ne répondent pas à la question générale.

## 5. Analyse

- **Pertinence** : très bonne. La source attendue est dans le top-3 pour 26 questions sur 26, et en rang 1 pour 23 sur 26.
- **Confusion entre articles voisins** : c'est le défaut principal. Elle prend trois formes : un article qui *mentionne* le sujet au lieu de le *définir* (Q03), une autre loi sur le même thème (Q13, résultats parasites de `member_2`), et deux articles symétriques dont le sens est inversé (Q15).
- **Contexte manquant** : certains articles renvoient à d'autres (par exemple l'Art. 75 de la loi sur la sécurité sociale renvoie à l'Art. 202 du Code du travail). Le chatbot ne trouvera pas la règle complète s'il ne récupère que l'article cité.
- **Références** : le numéro d'article et le fichier sont toujours corrects dans les résultats observés. En revanche, la référence affichée est peu lisible : `law_name` vaut `65.99_16-7-2026` (et non « مدونة الشغل »), `member_2_clean` pour la loi sur le travail domestique, et `p. 1-108` est la plage de tout le document, pas la page de l'article.
- **Scores** : les trois questions hors corpus (vol, permis de conduire, registre du commerce) ont un meilleur score de **0,518, 0,539 et 0,509**. Les bons résultats visibles dans le rapport ont des scores de 0,666 à 0,755. Les résultats faux mais liés au sujet (Q03, Q13, Q15) ont des scores de 0,67 à 0,72 : **un seuil de score écarte les questions hors sujet, mais pas les articles voisins trompeurs**.

## 6. Recommandations

1. **K recommandé : 3** pour l'étape de génération (100 % de Hit et de Recall, peu de bruit). Garder **K = 5** si le chatbot doit répondre à des questions qui couvrent plusieurs articles, et récupérer 10 candidats seulement si un reranker est ajouté.
2. **Seuil de score minimal (`min_score`) : entre 0,55 et 0,60 à titre provisoire.** Le meilleur score des questions hors corpus est 0,539 (3 questions), donc un seuil de 0,55 les écarte toutes. Avant de le fixer, vérifier dans le tableau « Détail par question » du nouveau rapport (colonne « Score de la source attendue ») qu'aucune bonne réponse n'a un score plus bas que le seuil. Ce seuil repose sur 3 questions hors corpus seulement.
3. **Reranking** avec un cross-encoder multilingue (par exemple `BAAI/bge-reranker-v2-m3`) sur les 10 premiers résultats : c'est la meilleure piste contre les erreurs de type Q03 et Q15, où l'écart de score est de 0,006 à 0,017.
4. **Filtres de métadonnées par loi** (`source_file` ou `law_name`) quand la question nomme un texte (« الضمان الاجتماعي », « الإضراب », « العمال المنزليين »). Cela corrigerait Q13 et les résultats parasites de `member_2`. Cela demande au Groupe 1 de corriger `law_name`.
5. **Recherche hybride** (BM25 + vecteurs) pour les questions qui citent un numéro d'article ou un terme exact (« المادة 202 »).
6. **Récupération des articles référencés** : quand un chunk contient « طبقا لأحكام المادة N », ajouter le chunk de l'article N au contexte.
7. **Corrections de données pour les Groupes 1 et 2** :
   - remplacer `law_name` (nom de fichier ou date) par le vrai nom de la loi ; pour `member_1_structured.txt`, `law_name` est identique pour tout le fichier alors qu'il contient plusieurs lois (sécurité sociale, accidents du travail, protection des données) ;
   - **rendre l'identifiant d'article unique** : 161 couples (fichier, numéro d'article) sur 1077 apparaissent plusieurs fois, avec des lois différentes (par exemple `member_1` Art. 3 existe 3 fois). Répartition : `member_1` 89, `member_2` 41, `member_5` 25, `member_3` 5, `member_4` 1 ;
   - corriger `page_range` (vide pour 779 chunks, plage du document entier pour les autres) ;
   - supprimer ou fusionner les 11 textes dupliqués (30 chunks) ;
   - normaliser `article_number` (valeurs en lettres arabes comme « الأولى », ou « 16 المكرر ثلاث مرات »).

## 7. Limites de ce test

- Seulement **26 questions** : chaque question pèse environ 4 points de pourcentage.
- Les questions ont été rédigées à partir du texte des articles : les scores sont probablement **optimistes** par rapport à de vraies questions d'utilisateurs, plus vagues, ou écrites en dialecte.
- Une seule source jugée correcte par question (sauf Q10, Q11) : pour Q13, les Art. 198 et 202 du Code du travail sont en partie pertinents, donc le résultat « rang 3 » est plus sévère que la réalité.
- Seulement **3 questions hors corpus** et **1 question en français** : le seuil de score et le comportement multilingue sont à confirmer.
- Aucune question en dialecte marocain ni avec des fautes de frappe.
- Le contenu des réponses n'est pas évalué : seul le retrieval l'est (la génération par un LLM est une phase suivante).

## 8. Prochaines étapes

1. Ajouter des questions plus difficiles (vagues, en dialecte, en français, avec fautes) et d'autres questions hors corpus, pour confirmer le seuil de score.
2. Mesurer l'effet du filtre par loi et du reranker sur Q03, Q13 et Q15.
3. Revoir les erreurs en réunion avec les Groupes 1 et 2 (problèmes de métadonnées, identifiants d'article en double et textes dupliqués).
