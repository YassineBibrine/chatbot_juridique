# Test de l'approche hybride (RAG vectoriel + BM25)

- **Jeu de test :** `test-set/test_set_v2.json` (104 questions dont **101 évaluées** et 3 hors corpus)
- **Index vectoriel :** `BAAI/bge-m3` (1024 dimensions, similarité cosinus sur 1 428 chunks)
- **Index lexical :** `BM25Okapi` (normalisation arabe + `text`, `article_number`, `chapter`, `section`)

## 1. Comparaison globale (101 questions notées)

| Méthode | Hit@1 | Recall@1 | Hit@3 | Recall@3 | Hit@5 | Recall@5 | Hit@10 | MRR@10 | Temps moyen/requête |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Vectoriel (BGE-M3) | 78.2% | 73.6% | 96.0% | 94.6% | 96.0% | 95.0% | 97.0% | 0.868 | 291.89 ms |
| BM25 (Lexical) | 66.3% | 62.4% | 83.2% | 80.2% | 87.1% | 85.6% | 92.1% | 0.758 | 10.91 ms |
| Hybride RRF (k=60) | 71.3% | 67.3% | 89.1% | 87.1% | 91.1% | 89.4% | 95.0% | 0.802 | 302.90 ms |
| Hybride Pondéré (alpha=0.7) | 76.2% | 72.3% | 94.1% | 92.2% | 96.0% | 95.0% | 99.0% | 0.852 | 303.07 ms |
| Hybride Pondéré (alpha=0.5) | 74.3% | 70.3% | 91.1% | 88.4% | 92.1% | 90.8% | 95.0% | 0.825 | 303.07 ms |

## 2. Détail complet par valeur de K

### Vectoriel (BGE-M3)

| K | Hit@K | Recall@K | Precision@K | MRR@K |
|---:|---:|---:|---:|---:|
| 1 | 78.2% | 73.6% | 78.2% | 0.782 |
| 3 | 96.0% | 94.6% | 35.0% | 0.866 |
| 5 | 96.0% | 95.0% | 21.2% | 0.866 |
| 10 | 97.0% | 97.0% | 10.9% | 0.868 |

### BM25 (Lexical)

| K | Hit@K | Recall@K | Precision@K | MRR@K |
|---:|---:|---:|---:|---:|
| 1 | 66.3% | 62.4% | 66.3% | 0.663 |
| 3 | 83.2% | 80.2% | 29.0% | 0.741 |
| 5 | 87.1% | 85.6% | 18.8% | 0.751 |
| 10 | 92.1% | 91.1% | 10.0% | 0.758 |

### Hybride RRF (k=60)

| K | Hit@K | Recall@K | Precision@K | MRR@K |
|---:|---:|---:|---:|---:|
| 1 | 71.3% | 67.3% | 71.3% | 0.713 |
| 3 | 89.1% | 87.1% | 31.7% | 0.792 |
| 5 | 91.1% | 89.4% | 19.8% | 0.797 |
| 10 | 95.0% | 94.4% | 10.5% | 0.802 |

### Hybride Pondéré (alpha=0.7)

| K | Hit@K | Recall@K | Precision@K | MRR@K |
|---:|---:|---:|---:|---:|
| 1 | 76.2% | 72.3% | 76.2% | 0.762 |
| 3 | 94.1% | 92.2% | 34.0% | 0.843 |
| 5 | 96.0% | 95.0% | 21.2% | 0.848 |
| 10 | 99.0% | 99.0% | 11.1% | 0.852 |

### Hybride Pondéré (alpha=0.5)

| K | Hit@K | Recall@K | Precision@K | MRR@K |
|---:|---:|---:|---:|---:|
| 1 | 74.3% | 70.3% | 74.3% | 0.743 |
| 3 | 91.1% | 88.4% | 32.3% | 0.818 |
| 5 | 92.1% | 90.8% | 20.2% | 0.821 |
| 10 | 95.0% | 95.0% | 10.7% | 0.825 |

## 3. Performance par catégorie (Hit@1 / Hit@5 / MRR@5)

| Catégorie (nb) | Vectoriel seul | BM25 seul | Hybride RRF | Hybride α=0.7 |
|---|---|---|---|---|
| article précis (66) | 74% / 95% / 0.84 | 76% / 91% / 0.82 | 77% / 94% / 0.84 | 79% / 98% / 0.87 |
| langage courant (20) | 85% / 95% / 0.89 | 45% / 80% / 0.61 | 60% / 80% / 0.69 | 65% / 85% / 0.74 |
| plusieurs articles (10) | 80% / 100% / 0.90 | 70% / 90% / 0.80 | 70% / 100% / 0.82 | 70% / 100% / 0.85 |
| autre loi (travail domestique) (2) | 100% / 100% / 1.00 | 0% / 50% / 0.12 | 0% / 100% / 0.42 | 100% / 100% / 1.00 |
| sécurité sociale (2) | 100% / 100% / 1.00 | 50% / 100% / 0.62 | 100% / 100% / 1.00 | 100% / 100% / 1.00 |
| question en français (1) | 100% / 100% / 1.00 | 0% / 0% / 0.00 | 0% / 0% / 0.00 | 100% / 100% / 1.00 |

## 4. Questions hors corpus (test de robustesse)

| ID | Question | Top score Vectoriel | Top score BM25 | Top source |
|---|---|---:|---:|---|
| Q14 | ما هي عقوبة السرقة في القانون الجنائي؟ | 0.518 | 19.82 | `member_1_structured.txt art.54` |
| Q28 | ما هي شروط الحصول على رخصة السياقة؟ | 0.539 | 20.77 | `member_4.cleaned.txt art.516` |
| Q29 | كيف يمكن تسجيل شركة تجارية في السجل التجاري؟ | 0.509 | 24.58 | `member_4.cleaned.txt art.411` |

## 5. Exemples où l'hybride améliore le vectoriel seul

- **Q13** (*article précis*) : « كيف يحتسب التعويض عن الساعات الإضافية في نظام الضمان الاجتماعي؟ » — rang Vectoriel : `3`, rang BM25 : `1`, rang Hybride : **`2`**
- **Q32** (*article précis*) : « على من لا يجري نظام الضمان الاجتماعي حسب القانون 02.24؟ » — rang Vectoriel : `2`, rang BM25 : `1`, rang Hybride : **`1`**
- **Q33** (*article précis*) : « كيف تحتسب مدد الاشتراك في نظام خاص أو عند مشغل معفى من الانخراط في الصندوق؟ » — rang Vectoriel : `2`, rang BM25 : `1`, rang Hybride : **`1`**
- **Q36** (*langage courant*) : « كم مرة ينعقد المجلس الإداري للصندوق الوطني للضمان الاجتماعي في السنة وكيف تتخذ قراراته؟ » — rang Vectoriel : `29`, rang BM25 : `3`, rang Hybride : **`7`**
- **Q38** (*article précis*) : « ما هي التزامات المشغل تجاه الصندوق الوطني للضمان الاجتماعي عند تشغيل الأجراء؟ » — rang Vectoriel : `2`, rang BM25 : `2`, rang Hybride : **`1`**
- **Q41** (*article précis*) : « ما هو آخر أجل لتقديم طلبات الاسترداد الجزئي أو تأسيس إيراد قابل للأيلولة؟ » — rang Vectoriel : `22`, rang BM25 : `2`, rang Hybride : **`4`**
- **Q46** (*langage courant*) : « ما حكم عدم رد المصاب أو ذوي حقوقه على عروض التأمين داخل الأجل القانوني؟ » — rang Vectoriel : `3`, rang BM25 : `2`, rang Hybride : **`2`**
- **Q51** (*article précis*) : « ما هو الأجل الأقصى لانخراط المشغلين وتسجيل مأجوريهم في التأمين الإجباري الأساسي عن المرض؟ » — rang Vectoriel : `2`, rang BM25 : `3`, rang Hybride : **`1`**

## 6. Exemples où le vectoriel seul devance l'hybride RRF

- **Q03** (*article précis*) : « كم عدد مندوبي الأجراء حسب عدد الأجراء في المقاولة؟ » — rang Vectoriel : **`2`**, rang BM25 : `7`, rang Hybride RRF : `3`
- **Q06** (*langage courant*) : « هل يمكن تشغيل القاصرين دون 18 سنة في أعمال خطيرة؟ » — rang Vectoriel : **`1`**, rang BM25 : `165`, rang Hybride RRF : `15`
- **Q10** (*plusieurs articles*) : « كيف يحتسب التعويض عن الفصل وما هو الأجر المعتمد في تقديره؟ » — rang Vectoriel : **`1`**, rang BM25 : `17`, rang Hybride RRF : `4`
- **Q16** (*langage courant*) : « هل يمكن للمشغل أن يفصلني لأنني منخرط في نقابة؟ » — rang Vectoriel : **`1`**, rang BM25 : `1230`, rang Hybride RRF : `28`
- **Q23** (*autre loi (travail domestique)*) : « كم يوما من العطلة السنوية المؤدى عنها تستفيد منها العاملة المنزلية؟ » — rang Vectoriel : **`1`**, rang BM25 : `6`, rang Hybride RRF : `2`
- **Q24** (*autre loi (travail domestique)*) : « ما هي مدة الراحة الأسبوعية للعاملة المنزلية؟ » — rang Vectoriel : **`1`**, rang BM25 : `4`, rang Hybride RRF : `3`
- **Q27** (*question en français*) : « Quelle est la durée légale du travail par semaine dans les activités non agricoles ? » — rang Vectoriel : **`1`**, rang BM25 : `1237`, rang Hybride RRF : `6`
- **Q40** (*article précis*) : « ما هي نسبة العجز المطلوبة لكي يتمكن المصاب من طلب استرداد جزء من الإيراد العمري نقدا؟ » — rang Vectoriel : **`1`**, rang BM25 : `2`, rang Hybride RRF : `2`
