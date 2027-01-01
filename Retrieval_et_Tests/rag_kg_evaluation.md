# Évaluation retrieval : RAG vectoriel vs RAG + Knowledge Graph

## Méthode

- Jeu de test : `C:\Users\lenovo\chatbot_juridique\test_data\test_set_v2.json` (104 questions, 101 avec sources attendues, 3 hors corpus).
- Baseline : top-5 passages BGE-M3/Chroma.
- RAG + KG : mêmes passages, complétés par les chunks d'au plus 5 articles reliés par `RENVOIE_A` dans Neo4j.
- Les sources attendues sont vérifiées par nom de fichier et numéro d'article.
- Comme le KG ajoute des passages, la taille du contexte varie. Les résultats mesurent la couverture du contexte, pas une comparaison à budget de tokens identique.

## Résultats globaux

| Méthode | Passages moyens | Hit (au moins une source) | Recall des sources |
|---|---:|---:|---:|
| RAG vectoriel top-5 | 5.00 | 96.0% | 95.0% |
| RAG + KG | 7.38 | 96.0% | 95.0% |

- Questions où le KG augmente le recall : **0**.
- Questions où le KG retrouve une source alors que la baseline n'en avait aucune : **0**.
- Temps moyen par question : RAG **135.6 ms** ; expansion Neo4j et récupération des chunks **131.4 ms**.

## Résultats par catégorie

| Catégorie | Questions | Hit RAG | Hit RAG + KG | Recall RAG | Recall RAG + KG |
|---|---:|---:|---:|---:|---:|
| article précis | 66 | 95.5% | 95.5% | 95.5% | 95.5% |
| autre loi (travail domestique) | 2 | 100.0% | 100.0% | 100.0% | 100.0% |
| langage courant | 20 | 95.0% | 95.0% | 95.0% | 95.0% |
| plusieurs articles | 10 | 100.0% | 100.0% | 90.0% | 90.0% |
| question en français | 1 | 100.0% | 100.0% | 100.0% | 100.0% |
| sécurité sociale | 2 | 100.0% | 100.0% | 100.0% | 100.0% |

## Questions aidées par le KG

Aucune source attendue supplémentaire n'a été retrouvée par le KG.

## Limites de cette évaluation

- Ce test évalue la récupération des passages, pas la justesse des réponses générées.
- Les passages ajoutés augmentent la longueur du contexte ; une comparaison à budget fixe de tokens reste à faire.
- Les questions hors corpus sont exclues des mesures Hit/Recall ; le KG ne constitue pas un détecteur de questions hors périmètre.
- Les relations `RENVOIE_A` proviennent d'une validation automatique partielle et doivent rester soumises à une vérification juridique humaine.
- Certaines métadonnées source regroupent plusieurs textes sous un même titre ; les identifiants d'articles sont disambiguïsés, mais les titres doivent être audités.
- Pour l'évaluation finale du chatbot, tester aussi les réponses et citations sur les mêmes questions, notamment les délais et conditions.

Questions hors corpus observées : **3**.
