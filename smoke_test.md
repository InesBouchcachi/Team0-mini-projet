# Smoke Test — Team 0
## LongEval French — pipeline spaCy + NLTK + Snowball

> **Important :** ce document remplace l'ancien smoke test fondé sur le tokenizer UTF de Terrier.
> Les valeurs de l'ancienne branche UTF (notamment MAP = 0.223090) ne valident pas le pipeline actuel.
> Les champs marqués **À RENSEIGNER** doivent être remplis à partir des sorties réelles de l'exécution finale.
> Ne pas recopier les statistiques d'un ancien index ni celles des tests de 1 000, 10 000 ou 100 000 documents.

## 1. Configuration validée

| Élément | Configuration |
|---|---|
| Collection | LongEval French Training Collection, archive `2023_01` |
| Documents | `Documents/Json/*.txt` (JSON Lines) |
| Identifiant source | `id` |
| Champ textuel | `contents` |
| Tokenizer linguistique | `spacy.blank("fr")` |
| Filtrage | `token.is_alpha` |
| Normalisation | minuscules |
| Stopwords | NLTK French |
| Stemming | NLTK `SnowballStemmer("french")` |
| Transmission à Terrier | texte prétraité, séparé par espaces |
| Tokenizer Terrier | `whitespace` |
| Stemmer/stopwords Terrier | désactivés (`None`) |
| Paramètres BM25 de référence | `k1=1.2`, `b=0.75` |
| Index final | `results/longeval_french_index_spacy_final` |

La fonction de référence est celle de `preprocessing.py`. Le même traitement doit être appliqué aux documents et aux requêtes. `spacy.blank("fr")` fournit un tokenizer, pas une lemmatisation.

## 2. Vérification des données source

| Contrôle | Valeur attendue / observée |
|---|---:|
| Fichiers JSONL (`*.txt`) | 127 |
| Documents source | 2 049 729 |
| Requêtes | 599 |
| Qrels | 9 785 |
| QIDs uniques | 599 |
| Documents distincts référencés par les qrels | 6 330 |
| Doublons `(qid, docno)` | 0 |

**Statut :** contrôles initiaux documentés comme réussis. Les nombres ci-dessus concernent les données source, pas automatiquement l'index final.

## 3. Vérification de l'index final

À exécuter sur l'index spaCy + Snowball final, et non sur l'ancien index UTF.

| Contrôle | Résultat final |
|---|---:|
| Documents dans l'index | **À RENSEIGNER** |
| Tokens dans l'index | **À RENSEIGNER** |
| Termes uniques | **À RENSEIGNER** |
| Postings | **À RENSEIGNER** |
| Documents vides | **À RENSEIGNER** |
| `docno` qrels présents | **À RENSEIGNER / 6 330 attendus** |
| `docno` qrels absents | **À RENSEIGNER / 0 attendu** |

Commandes de contrôle :

```powershell
python -c "import pyterrier as pt; pt.java.init(); i=pt.terrier.TerrierIndex('results/longeval_french_index_spacy_final'); print(i.collection_statistics())"
```

La vérification des `docno` doit être exécutée avec le script de contrôle correspondant à l'index final. Ne pas recopier automatiquement l'ancien résultat 6 330/6 330 : il doit être confirmé sur cet index.

## 4. Test de cohérence du prétraitement

Le pipeline doit être identique pour documents et requêtes :

1. spaCy tokenizer français ;
2. conservation des tokens alphabétiques ;
3. passage en minuscules ;
4. suppression des stopwords NLTK français ;
5. stemming Snowball français ;
6. transmission à Terrier via `whitespace`, sans second stemming ni seconde suppression des stopwords.

Deux requêtes URL sont connues pour devenir vides avec `token.is_alpha` :

- `q012325769804478` — `emplois.inclusion.beta.gouv.fr`
- `q012325769804782` — `impots.goouv.fr`

Elles doivent apparaître dans le rapport des requêtes vides. Elles ne doivent pas être supprimées silencieusement. Toute modification de la règle URL doit être appliquée aux documents et aux requêtes ; si elle modifie les tokens documentaires, l'index doit être reconstruit.

## 5. Test de recherche BM25

Requête de test : `affaire outreau`

| Paramètre | Valeur |
|---|---:|
| `k1` | 1.2 |
| `b` | 0.75 |
| Nombre maximal de résultats | 10 |

Résultat de l'exécution finale :

- Nombre de documents retournés : **À RENSEIGNER**
- `docno` présents : **À RENSEIGNER**
- Scores BM25 numériques : **À RENSEIGNER**
- Résultats triés par score décroissant : **À RENSEIGNER**

Un résultat historique sur une ancienne configuration donnait `doc012305915424` en première position avec un score de `32.798478`. Ne pas le présenter comme résultat du nouvel index sans l'avoir reproduit.

## 6. Évaluation BM25 — configuration actuelle

Les résultats corrigés disponibles pour la branche spaCy + Snowball sont :

| Métrique | Baseline `k1=1.2`, `b=0.75` |
|---|---:|
| MAP | 0.219654 |
| MRR | 0.417660 |
| P@5 | 0.221703 |
| P@10 | 0.189482 |
| P@100 | 0.046244 |
| Recall@5 | 0.158279 |
| Recall@10 | 0.268525 |
| Recall@100 | 0.635819 |
| nDCG@5 | 0.193658 |
| nDCG@10 | 0.232797 |
| nDCG@100 | 0.366135 |

Source : grille corrigée `evaluation_bm25_spacy_snowball.csv`. Ces métriques ne doivent pas être mélangées avec l'ancienne baseline UTF (MAP 0.223090).

**Résultat :** évaluation déjà exécutée avec le prétraitement des requêtes corrigé. Pour une validation finale, relancer `eval.py` sur l'index final actuellement livré et archiver le CSV produit.

## 7. Critères de réussite

Le smoke test ne peut être déclaré entièrement PASS que si tous les contrôles suivants sont confirmés sur la version finale :

- [ ] Index final chargeable.
- [ ] 2 049 729 documents présents.
- [ ] Statistiques tokens/termes/postings enregistrées.
- [ ] 599 requêtes lues.
- [ ] 6 330 `docno` qrels présents, aucun absent.
- [ ] Prétraitement des requêtes identique à celui des documents.
- [ ] Requête BM25 non vide retourne des documents avec scores.
- [ ] `eval.py` termine sans erreur et produit le CSV attendu.
- [ ] CSV et logs archivés avec la version du code et les paramètres utilisés.

## 8. Conclusion

Les tests historiques démontrent que le corpus, PyTerrier/Terrier et BM25 ont fonctionné dans les versions précédentes. Toutefois, seule une exécution sur l'index `longeval_french_index_spacy_final` permet de certifier la configuration actuelle. Tant que les cases de la section 7 et les statistiques de la section 3 ne sont pas renseignées, le statut correct est **validation fonctionnelle partielle — validation finale à confirmer**.
