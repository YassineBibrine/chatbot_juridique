# Résolution des entités et validation des relations (Ikram)

## Exécution
Depuis le dossier knowledge_graph : `python validation/validation.py` (Python 3, aucune dépendance).

## Méthode
- Entités : normalisation de l'arabe, variantes avec ou sans article défini, liste de synonymes et correction de certains types (règles dans le script).
- Renvois : preuve présente dans l'article, cible unique dans le même texte (un nouveau texte commence quand la numérotation repart à 1), ou dans un autre texte du corpus cité par son numéro. Les notes de modification sont rejetées.

## Résultats
| Mesure | Valeur |
|---|---|
| Mentions / entités uniques | 1398 / 838 |
| Relations en entrée | 817 |
| Validées automatiquement | 380 |
| Rejetées | 148 |
| À revoir | 289 |

## Contrôle
Relecture par une IA (Claude), sur extraits, de 40 relations tirées parmi les 151 nouvellement validées : aucune erreur évidente, 2 à confirmer.
Le fichier echantillon_relu_par_IA.csv concerne la première version des règles.

## Limites
- Aucune validation humaine ou juridique. Rappel non mesuré.
- Synonymes et types corrigés seulement pour une partie des entités.
- Le découpage des textes par numérotation est une heuristique.
- Les renvois vers une loi entière ou absente du corpus restent à revoir.
- SUBMITS_TO et NOTIFIES sont absents de l'ontologie.
