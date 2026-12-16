# Smoke Test – Team 0
## LongEval 2024 – French Collection

**Projet :** Information Retrieval  
**Équipe :** Team 0  
**Environnement :** Python 3.12.16, PyTerrier 1.1.2, Terrier 5.11, Java 27

---

## 1. Objectif

Ce document présente les tests effectués pour vérifier le bon fonctionnement du pipeline Information Retrieval de Team 0.

Les tests couvrent :
- L'intégrité des données.
- La cohérence des requêtes et des qrels.
- La construction et la validation de l'index Terrier.
- La correspondance des identifiants de documents.
- Le fonctionnement de la recherche BM25.
- L'évaluation des performances du système.

## 2. Vérification du dataset

Collection utilisée : LongEval 2024 – French Training Collection.

| Élément | Résultat |
|---|---:|
| Nombre de fichiers JSON | 127 |
| Nombre de documents | 2 049 729 |
| Documents contenant `id` et `contents` | Tous |
| Erreurs JSON | 0 |
| Nombre de requêtes | 599 |
| Nombre de qrels | 9 785 |

**Résultat : PASS**

Les fichiers JSON ont été lus sans erreur. Chaque document contient les champs nécessaires à l'indexation.

## 3. Vérification des requêtes et des qrels

Les fichiers utilisés sont :
- `Queries/train.trec`
- `Qrels/train.txt`

Résultats de `check_data.py` :

| Contrôle | Résultat |
|---|---:|
| Nombre de requêtes | 599 |
| Query IDs uniques | 599 |
| Query IDs dans les qrels | 599 |
| Requêtes sans qrels | 0 |
| Qrels sans requête | 0 |
| Documents pertinents | 4 362 |
| Documents non pertinents | 5 423 |
| Qrels dupliqués | 0 |

**Résultat : PASS**

Tous les identifiants de requêtes présents dans les qrels correspondent aux requêtes du fichier TREC. Aucun doublon de jugement pour une paire `(qid, docno)` n'a été détecté.

## 4. Vérification de l'indexation

L'index a été construit avec PyTerrier et Terrier.

Configuration utilisée :

| Paramètre | Valeur |
|---|---|
| Collection | LongEval 2024 – French |
| Format source | JSON |
| Champ identifiant | `id` |
| Champ textuel | `contents` |
| Métadonnée Terrier | `docno` |
| Tokenisation | UTF |
| Stemming | FrenchSnowballStemmer |
| Stopwords | NLTK French – 157 mots |

Résultats :

| Contrôle | Résultat |
|---|---:|
| Documents lus | 2 049 729 |
| Documents dans l'index | 2 049 729 |
| Documents vides signalés | 27 |
| Version Terrier | 5.11 |

**Résultat : PASS**

Tous les documents ont été comptabilisés dans l'index.

Terrier a signalé 27 documents vides, qui ne contiennent pas de contenu indexable. Cet avertissement n'a pas empêché la construction de l'index.

## 5. Vérification des identifiants des documents

Le fichier `check_index.py` a permis de vérifier que les identifiants des documents présents dans les qrels existent dans l'index.

| Contrôle | Résultat |
|---|---:|
| Documents uniques dans les qrels | 6 330 |
| Documents trouvés dans l'index | 6 330 |
| Documents absents de l'index | 0 |

**Résultat : PASS**

Tous les documents référencés dans les qrels ont été retrouvés dans l'index Terrier.

## 6. Test de recherche BM25

Une recherche de test a été effectuée avec la requête :

`affaire outreau`

Configuration BM25 :

| Paramètre | Valeur |
|---|---:|
| k1 | 1.2 |
| b | 0.75 |
| Nombre maximal de résultats | 10 |

Résultat :
- 10 documents retournés.
- Identifiants `docno` présents.
- Rangs attribués.
- Scores BM25 calculés.

Exemple :

| docno | rank | score |
|---|---:|---:|
| doc012305915424 | 0 | 32.798478 |
| doc012304915803 | 1 | 32.616095 |
| doc012303512582 | 2 | 32.542231 |
| doc012311802151 | 3 | 32.332365 |
| doc012301309597 | 4 | 31.460935 |

**Résultat : PASS**

Le système retourne correctement des documents classés par score BM25 décroissant.

## 7. Évaluation du système

L'évaluation a été réalisée avec les 599 requêtes et les 9 785 jugements de pertinence.

Métriques utilisées :
- MAP
- Precision at 5 (P@5)
- Recall at 5 (R@5)
- NDCG at 5

Résultats de référence :

| Métrique | Résultat |
|---|---:|
| MAP | 0.223090 |
| P@5 | 0.228715 |
| R@5 | 0.163048 |
| NDCG@5 | 0.197875 |

**Résultat : PASS**

L'évaluation s'est exécutée sans erreur et les résultats ont été enregistrés dans :

`results/evaluation_bm25.csv`

Ces valeurs constituent la baseline de Team 0. Elles ne permettent pas, à elles seules, de conclure que le système est performant ou supérieur à une autre configuration.

## 8. Vérification de la configuration enregistrée

Le fichier `data.properties` de l'index a été inspecté.

Propriétés vérifiées :

- `index.terrier.version = 5.11`
- `num.Documents = 2049729`
- `index.meta.key-names = docno`
- `index.meta.value-lengths = 64`
- `termpipelines` contient le traitement personnalisé des stopwords et `FrenchSnowballStemmer`.
- La liste des stopwords est enregistrée dans `pyterrier.stopwords`.

**Résultat : PASS pour l'inspection de la configuration enregistrée.**

La vérification indépendante de l'équivalence exacte entre le traitement des requêtes et celui des documents reste à compléter.

## 9. Avertissements

Deux avertissements ont été observés :

1. Terrier signale 27 documents vides pendant l'indexation.
2. Java 27 affiche un avertissement relatif à l'accès natif de la bibliothèque Zstandard (`zstd`).

Ces avertissements n'ont pas empêché l'indexation, la recherche ou l'évaluation.

## 10. Conclusion

Les tests réalisés confirment que :

- Le dataset est lisible et exploitable.
- Les requêtes et les qrels sont cohérents.
- L'index Terrier contient les 2 049 729 documents comptabilisés.
- Tous les 6 330 identifiants de documents évalués existent dans l'index.
- La recherche BM25 fonctionne.
- L'évaluation retourne les quatre métriques demandées.

L'index et le pipeline de base sont opérationnels.

**Statut global : VALIDATION FONCTIONNELLE RÉUSSIE.**

Certaines vérifications complémentaires du preprocessing des requêtes restent à effectuer avant de considérer le pipeline entièrement documenté et prêt pour une comparaison expérimentale.