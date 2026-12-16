# Team 0 — Infrastructure de recherche d'information pour LongEval French

> **Projet :** *Selective LLM-Based Query Expansion for French Information Retrieval*  
> **Rôle de Team 0 :** préparation de l'infrastructure de recherche, construction de l'index Terrier, configuration du traitement du français et mise à disposition d'une évaluation BM25 reproductible.

Ce dépôt contient les scripts et la documentation nécessaires pour construire et interroger un index de la collection française LongEval. La collection complète et l'index généré ne doivent pas être ajoutés au dépôt Git.

---

## 1. Objectif

Team 0 fournit une infrastructure commune destinée aux équipes qui étudient ensuite l'expansion des requêtes par LLM. Cette infrastructure doit permettre de comparer des systèmes de recherche dans des conditions cohérentes : même collection documentaire, mêmes identifiants, mêmes requêtes et qrels, même prétraitement linguistique et même protocole d'évaluation.

Les responsabilités principales sont :

- télécharger et inspecter la collection LongEval French Training ;
- vérifier les documents, les identifiants, les requêtes et les jugements de pertinence ;
- définir un prétraitement du français reproductible ;
- construire un index inversé avec PyTerrier/Terrier ;
- utiliser BM25 comme modèle de référence ;
- fournir un script d'évaluation partagé et des tests de bon fonctionnement.

Les travaux d'expansion complète et sélective par LLM relèvent des expériences ultérieures des autres équipes. Team 0 fournit leur base de comparaison.

## 2. Données

### 2.1 Collection utilisée

La collection locale utilisée pendant le développement se trouve dans le répertoire `2023_01/French` de l'archive LongEval Train Collection :

```text
C:\Users\DELL\Downloads\LongEval Train Collection\
└── LongEval Train Collection\
    └── 2023_01\
        └── French\
```

La page officielle de données LongEval indiquée dans le cahier des charges est :

- <https://clef-longeval.github.io/2024/data/>

**Important :** le chemin extrait observé contient le sous-répertoire `2023_01`. Il faut conserver le nom et la version exacts de l'archive réellement distribuée au cours du projet dans toute nouvelle reproduction. Le lien direct du fichier ZIP effectivement téléchargé n'est pas consigné dans les éléments de travail disponibles.

### 2.2 Organisation des données

```text
French/
├── Documents/
│   ├── Json/
│   │   └── collector_kodicare_*.txt
│   └── Trec/
│       └── collector_kodicare_*.txt
├── Queries/
│   ├── train.trec
│   └── train.tsv
└── Qrels/
    └── train.txt
```

Observations sur les fichiers :

- `Documents/Json` contient 127 fichiers dont l'extension est `.txt`, mais dont le contenu est du JSON Lines (JSONL) : chaque ligne contient un objet JSON, ou une liste d'objets selon le fichier.
- `Documents/Trec` contient les documents au format TREC.
- `Queries/train.trec` contient les requêtes officielles utilisées par `eval.py`.
- `Qrels/train.txt` contient les jugements de pertinence.
- La lecture utilisée par le script d'indexation actuel parcourt les fichiers `*.txt` du dossier `Documents/Json`.

### 2.3 Vérifications réalisées

Les contrôles disponibles donnent les résultats suivants :

| Élément | Résultat |
|---|---:|
| Documents dans la collection complète | 2 049 729 |
| Fichiers JSONL | 127 |
| Fichiers TREC | 127 |
| Requêtes | 599 |
| QIDs uniques | 599 |
| Jugements qrels | 9 785 |
| Documents distincts présents dans les qrels | 6 330 |
| Jugements non pertinents (label 0) | 5 423 |
| Jugements pertinents (label 1) | 2 891 |
| Jugements très pertinents (label 2) | 1 471 |
| QIDs de requêtes absents des qrels | 0 |
| QIDs des qrels absents des requêtes | 0 |
| Doublons qrels détectés lors du contrôle initial | 0 |

Les identifiants externes `docno` doivent être conservés exactement : ils assurent la correspondance entre les documents indexés et les documents référencés par les qrels.

> **Contrôle à refaire sur chaque nouvel index final :** vérifier explicitement que les 6 330 `docno` distincts des qrels sont présents dans l'index spaCy final. La cohérence initiale des qrels et la présence de tous ces identifiants dans l'ancien index ne remplacent pas cette vérification sur un nouvel index.

## 3. Environnement logiciel

Environnement observé pendant le développement :

| Composant | Version / configuration |
|---|---|
| Système | Windows 11 |
| Terminal | PowerShell |
| Python | 3.12.16 |
| PyTerrier | 1.1.2 |
| Terrier | 5.11 |
| Java | JDK 27.0.1.1 |
| spaCy | version exacte à relever dans l'environnement final |
| NLTK | version exacte à relever dans l'environnement final |
| pandas | version exacte à relever dans l'environnement final |

PyTerrier utilise Terrier, qui fonctionne sur Java. Les variables `JAVA_HOME` et `PATH` doivent donc désigner un JDK fonctionnel avant l'initialisation de PyTerrier.

### 3.1 Création de l'environnement virtuel

Depuis PowerShell, à la racine du projet :

```powershell
cd C:\Users\DELL\team0

uv venv --python 3.12
.\.venv\Scripts\Activate.ps1
```

Si PowerShell bloque l'activation du script dans la session courante, appliquer la politique adaptée à l'utilisateur ou à la session conformément aux règles de la machine. Ne pas désactiver globalement les protections du système sans nécessité.

### 3.2 Installation des dépendances

```powershell
python -m pip install --upgrade pip
python -m pip install python-terrier==1.1.2 spacy nltk pandas
python -m nltk.downloader stopwords
```

Le code utilise la liste française de stopwords de NLTK. Cette liste doit être disponible localement avant l'exécution de `preprocessing.py`.

Pour enregistrer les versions exactes de l'environnement utilisé dans une reproduction :

```powershell
python -c "import sys, pyterrier, spacy, nltk, pandas; print('Python:', sys.version); print('PyTerrier:', pyterrier.__version__); print('spaCy:', spacy.__version__); print('NLTK:', nltk.__version__); print('pandas:', pandas.__version__)"
```

La version de Terrier et la version de Java peuvent être relevées après initialisation de PyTerrier :

```powershell
python -c "import pyterrier as pt; pt.java.init(); print('Terrier:', pt.terrier.version()); print('Java:', pt.java.J.System.getProperty('java.version'))"
```

### 3.3 Configuration Java dans PowerShell

Pour l'installation utilisée pendant le développement :

```powershell
$env:JAVA_HOME = "C:\Program Files\Java\jdk-27.0.1.1"
$env:Path = "$env:JAVA_HOME\bin;$env:Path"

java -version
where.exe java
```

Ces variables sont définies pour la session PowerShell courante. Il faut les redéfinir dans une nouvelle session, sauf si elles ont été configurées durablement dans Windows.

---

## 4. Prétraitement du français

Le prétraitement final combine spaCy, NLTK et Snowball. La même fonction de prétraitement doit être utilisée pour les documents, les requêtes originales et les futures requêtes enrichies.

### 4.1 Pipeline utilisé

| Ordre | Opération | Implémentation |
|---:|---|---|
| 1 | Tokenisation linguistique française | `spacy.blank("fr")` et `nlp.pipe()` |
| 2 | Filtrage lexical | Conservation des tokens pour lesquels `token.is_alpha` est vrai |
| 3 | Normalisation | `token.text.lower()` |
| 4 | Suppression des stopwords | `nltk.corpus.stopwords.words("french")` — 157 mots dans l'environnement testé |
| 5 | Stemming français | `SnowballStemmer("french").stem(word)` |
| 6 | Protection de la longueur des termes | `MAX_TERM_LENGTH = 256` ; les tokens après stemming qui dépassent ce seuil sont écartés et comptabilisés |

Le code de ce pipeline se trouve dans `preprocessing.py`.

Exemple conceptuel :

```text
Texte original : "Les systèmes de recherche documentaire"
                 ↓ spaCy
Tokens :         ["Les", "systèmes", "de", "recherche", "documentaire"]
                 ↓ lowercase + stopwords + Snowball
Termes :         [formes normalisées et racines Snowball]
```

`spacy.blank("fr")` fournit le tokenizer français de spaCy sans charger un modèle de lemmatisation. La réduction morphologique est effectuée par le stemmer Snowball de NLTK. Il faut donc décrire cette configuration comme **tokenisation spaCy + stemming Snowball**, et non comme une lemmatisation spaCy.

### 4.2 Pourquoi `tokeniser="whitespace"` apparaît dans le code Terrier

Le tokenizer linguistique est **spaCy**. Après traitement, Python transmet à Terrier une chaîne construite avec :

```python
{"docno": docno, "text": " ".join(tokens)}
```

Le tokenizer `whitespace` de Terrier ne fait que séparer cette chaîne sur les espaces afin de stocker les termes déjà préparés. Il ne remplace pas spaCy, ne réalise pas l'analyse linguistique française et ne fait pas le stemming. Dans cette configuration, `stemmer=None` et `stopwords=None` empêchent Terrier de refaire des opérations déjà exécutées en Python.

### 4.3 Limite de longueur des termes

La première tentative d'indexation pré-tokenisée utilisait la limite Terrier par défaut de 20 caractères. La création du lexique a échoué sur des termes dépassant la capacité réservée. La configuration stabilisée utilise `max.term.length=256` et le prétraitement écarte, après stemming, les tokens qui dépassent 256 caractères.

Cette règle ne tronque pas les tokens. Les tokens écartés sont comptabilisés et quelques exemples sont conservés dans les statistiques d'exécution. Sur le test de 100 000 documents, 3 tokens dépassant 256 caractères ont été écartés. Ce chiffre ne doit pas être présenté comme le nombre d'exclusions sur la collection complète : il correspond uniquement à ce test.

### 4.4 Requêtes particulières

Deux requêtes du jeu d'entraînement deviennent vides avec la règle `token.is_alpha`, car leur contenu est un nom de domaine :

- `q012325769804478` — `emplois.inclusion.beta.gouv.fr`
- `q012325769804782` — `impots.goouv.fr`

Les points rendent chaque chaîne non alphabétique au sens de `token.is_alpha`. Elles sont détectées par le contrôle des requêtes et ne doivent pas être supprimées silencieusement. Si une règle spéciale pour les URL est ajoutée, elle doit être appliquée de manière identique aux documents et aux requêtes, ce qui nécessite de reconstruire l'index si le traitement des documents change.

---

## 5. Construction de l'index

### 5.1 Principe

`build_index.py` lit les documents JSONL, conserve chaque `docno`, traite le texte avec `nlp.pipe()` de spaCy et `preprocess_doc()`, puis transmet les termes déjà prétraités à l'indexeur Terrier.

La configuration d'indexation stabilisée utilise notamment :

- indexeur Terrier standard de PyTerrier ;
- champ texte `text` contenant les termes prétraités séparés par des espaces ;
- `tokeniser="whitespace"` pour séparer les termes déjà préparés ;
- `stemmer=None` et `stopwords=None` côté Terrier ;
- `max.term.length=256` ;
- `store_positions=False` ;
- métadonnée `docno` avec une capacité configurée à 64 caractères.

L'index conserve les structures nécessaires au retrieval BM25, notamment les fréquences de termes, les postings et les statistiques de collection. Le stockage de positions n'est pas requis pour l'expérience BM25 actuelle.

### 5.2 Chemins utilisés

Chemin source observé :

```text
C:\Users\DELL\Downloads\LongEval Train Collection\LongEval Train Collection\2023_01\French\Documents\Json
```

Chemin prévu pour l'index complet spaCy + Snowball :

```text
results/longeval_french_index_spacy_final/
```

Le script doit être exécuté depuis la racine du projet, ou ses chemins doivent être adaptés si le dépôt est déplacé.

### 5.3 Tests progressifs effectués

| Test | Documents | Tokens prétraités | Termes uniques | Postings | Résultat |
|---|---:|---:|---:|---:|---|
| Petit test spaCy + whitespace | 1 000 | 527 692 | 33 004 | 300 969 | Index créé ; ce premier essai servait à tester le pipeline |
| Test stabilisé | 10 000 | 5 550 448 | 158 524 | 2 867 645 | Réussi |
| Test de validation à plus grande échelle | 100 000 | 56 205 920 | 699 899 | 27 800 899 | Réussi ; compteurs du prétraitement et de Terrier concordants |

Le test de 100 000 documents a aussi confirmé que le lexique pouvait contenir un terme de 206 caractères et que BM25 retournait des résultats. Un test synthétique distinct a confirmé l'enregistrement et la récupération d'un terme de 60 caractères.

**Statistiques de l'index final complet :** le nombre de documents attendu et validé par le script d'évaluation est de 2 049 729. Les nombres définitifs de tokens, de termes uniques et de postings doivent être copiés depuis la sortie de `build_index.py` ou `collection_statistics()` de l'index final. Ne pas substituer les statistiques de l'ancien index UTF ni celles des tests de 10 000 ou 100 000 documents.

### 5.4 Exécuter la construction

```powershell
cd C:\Users\DELL\team0
.\.venv\Scripts\Activate.ps1

$env:JAVA_HOME = "C:\Program Files\Java\jdk-27.0.1.1"
$env:Path = "$env:JAVA_HOME\bin;$env:Path"

python build_index.py
```

La construction complète est une opération longue et consommatrice en ressources. Il faut disposer de suffisamment d'espace disque, éviter la mise en veille et ne pas interrompre le processus pendant le merge final de Terrier.

Le script de production doit comparer le nombre de documents et le nombre de tokens produits par le prétraitement avec les statistiques de l'index final. Un index partiel ne doit jamais être utilisé comme index validé. En cas d'échec, conserver le dossier incomplet pour diagnostic et utiliser un nouveau chemin lors d'une nouvelle tentative.

---

## 5.4 Règle de cohérence des documents de validation

Le fichier `smoke_test.md` doit décrire exclusivement la configuration effectivement évaluée. Les anciens résultats UTF/Terrier (MAP 0.223090) sont historiques et ne doivent pas être présentés comme la validation du pipeline spaCy + NLTK + Snowball. Pour la configuration actuelle, la baseline corrigée documentée est MAP = 0.219654 avec `k1=1.2` et `b=0.75`. Les statistiques exactes de l'index complet doivent être relevées directement dans l'index final.

---

## 6. Vérification de l'index et smoke tests

Les tests successifs ont été utilisés pour limiter le risque d'une construction complète défaillante :

1. vérifier l'initialisation de Java et de PyTerrier ;
2. indexer un petit échantillon ;
3. ouvrir l'index et lire ses statistiques ;
4. inspecter le lexique, notamment les termes de plus de 20 caractères ;
5. exécuter une recherche BM25 ;
6. augmenter progressivement la taille du test ;
7. comparer les compteurs du prétraitement avec ceux de Terrier.

Pour afficher les statistiques de l'index final :

```powershell
python -c "import pyterrier as pt; pt.java.init(); i=pt.terrier.TerrierIndex('results/longeval_french_index_spacy_final'); print(i.collection_statistics())"
```

Pour qu'un smoke test final soit considéré comme complet, il doit en plus démontrer :

- que l'index final contient 2 049 729 documents ;
- que les 599 QIDs sont correctement lus ;
- que les `docno` retournés sont conservés exactement ;
- que les 6 330 `docno` qrels sont présents dans l'index ;
- que BM25 retrouve des documents pour des requêtes officielles non vides ;
- que le prétraitement des requêtes est identique à celui des documents.

---

## 7. Évaluation BM25

### 7.1 Chargement des requêtes et des qrels

Le script `eval.py` charge :

- `Queries/train.trec` : 599 requêtes avec leurs identifiants ;
- `Qrels/train.txt` : 9 785 jugements de pertinence.

Les QIDs des deux fichiers ont été vérifiés : les 599 identifiants de requêtes correspondent aux identifiants présents dans les qrels.

### 7.2 Prétraitement des requêtes

Les requêtes sont transformées avec la même fonction `preprocess_text()` que celle appliquée aux documents. Le pipeline de recherche utilise :

```python
query_preprocessor = pt.rewrite.tokenise(
    preprocess_text,
    matchop=True
)

system = query_preprocessor >> index.bm25(
    k1=k1,
    b=b,
    num_results=1000
)
```

Cette étape est essentielle : envoyer les requêtes brutes à un index contenant des tokens normalisés et stemmés crée une incohérence de vocabulaire et dégrade fortement les résultats.

Deux évaluations antérieures ne doivent donc pas être confondues :

- la première grille BM25, exécutée avec des requêtes non prétraitées, a obtenu un MAP maximal de 0,074600 ; elle est conservée comme trace d'un pipeline incohérent, pas comme résultat de référence ;
- la grille corrigée applique le prétraitement spaCy + Snowball aux requêtes et constitue la comparaison actuelle présentée ci-dessous.

### 7.3 Paramètres BM25

Le cahier des charges recommande comme point de départ :

- `k1 = 1.2`
- `b = 0.75`

Une grille exploratoire a testé :

- `k1 ∈ {0.8, 1.0, 1.2, 1.5}`
- `b ∈ {0.65, 0.75, 0.85}`

Les systèmes récupèrent jusqu'à 1 000 documents par requête.

### 7.4 Métriques

Le script calcule les métriques suivantes :

- Precision@5, Precision@10, Precision@100 ;
- Recall@5, Recall@10, Recall@100 ;
- MAP (`map`) ;
- nDCG@5, nDCG@10, nDCG@100 ;
- Reciprocal Rank (`recip_rank`, moyenne interprétée comme MRR dans le tableau agrégé).

Les qrels utilisent trois niveaux : 0 (non pertinent), 1 (pertinent) et 2 (très pertinent). Les jugements officiels ne doivent pas être modifiés. Pour les mesures graduées telles que nDCG, il faut conserver les niveaux de pertinence. Toute conversion en pertinence binaire pour une métrique qui l'exige doit être documentée.

### 7.5 Résultats de la grille corrigée spaCy + Snowball

Source : `evaluation_bm25_spacy_snowball.csv`.

| Métrique | Baseline (`k1=1.2`, `b=0.75`) | Meilleure valeur de la grille | Configuration gagnante |
|---|---:|---:|---|
| MAP | 0.219654 | **0.220888** | `k1=1.0`, `b=0.85` |
| MRR | **0.417660** | 0.417660 | `k1=1.2`, `b=0.75` |
| P@5 | 0.221703 | **0.226711** | `k1=1.5`, `b=0.65` |
| P@10 | 0.189482 | **0.191319** | `k1=1.0`, `b=0.85` |
| Recall@100 | 0.635819 | **0.640011** | `k1=1.5`, `b=0.85` |
| nDCG@5 | 0.193658 | **0.195530** | `k1=1.0`, `b=0.85` |
| nDCG@10 | 0.232797 | **0.233366** | `k1=1.0`, `b=0.85` |
| nDCG@100 | 0.366135 | **0.367429** | `k1=1.5`, `b=0.85` |

La configuration `k1=1.0`, `b=0.85` donne le meilleur MAP, P@10, nDCG@5 et nDCG@10 parmi les 12 configurations testées. Par rapport au baseline `1.2 / 0.75`, le MAP augmente de 0.001234 en valeur absolue, soit environ 0,56 % en relatif. Le gain est modeste ; il ne faut pas le présenter comme une amélioration majeure ni comme statistiquement significatif sans test statistique.

Configuration à conserver comme référence officielle : `BM25_default (k1=1.2, b=0.75)`. La configuration `k1=1.0, b=0.85` peut être rapportée séparément comme configuration optimisée sur la grille exploratoire.

### 7.6 Commande d'évaluation

```powershell
python eval.py
```

Le résultat corrigé est enregistré dans :

```text
results/evaluation_bm25_spacy_snowball.csv
```

Le script de contrôle des requêtes peut également produire :

```text
results/queries_vides_apres_preprocessing.csv
```

---

## 8. Comparaison historique des tokenizers et du stemming

Plusieurs variantes ont été testées au cours du développement. Il faut distinguer les comparaisons historiques sur l'ancienne chaîne Terrier UTF et les résultats actuels de la chaîne spaCy + Snowball.

### 8.1 Ancienne approche : tokenizer UTF de Terrier

La première version utilisait le tokenizer UTF intégré à Terrier, avec le traitement français géré dans le pipeline Terrier. La configuration historique documentée indiquait notamment : tokenizer UTF, stopwords français (157 mots) et stemmer français Snowball de Terrier.

Un index sans stemming a également été évalué dans cette ancienne branche. Les valeurs de MAP rapportées dans les sorties de projet sont :

| Ancienne configuration UTF | MAP |
|---|---:|
| UTF sans stemming | 0.211972 |
| UTF avec French Snowball stemming | 0.223090 |

L'écart historique est de +0.011119 en MAP absolu, soit environ +5,25 % en relatif en faveur du stemming. Cette observation soutient l'utilisation du stemming dans l'ancienne configuration UTF.

**Limite de comparaison :** les CSV bruts historiques des deux expériences ne sont pas présents parmi les artefacts contrôlés pour ce README. Les valeurs proviennent des résultats consignés pendant le développement. Elles doivent être confirmées à partir des CSV d'origine avant une publication scientifique définitive. En outre, cette comparaison porte sur la chaîne UTF historique ; elle ne constitue pas une expérience isolant le stemming dans la chaîne spaCy actuelle.

### 8.2 Nouvelle approche : spaCy + Snowball

La version actuelle utilise spaCy comme tokenizer linguistique, NLTK pour les stopwords et Snowball pour le stemming, avant de transmettre les termes à Terrier via son mécanisme whitespace. Elle a été testée progressivement sur 1 000, 10 000 et 100 000 documents, puis utilisée pour l'évaluation corrigée.

Le MAP baseline actuel est de 0.219654 et le meilleur MAP de la grille est de 0.220888.

Une comparaison stricte « spaCy sans stemming » contre « spaCy avec stemming » n'est pas disponible dans les résultats contrôlés ici. Il ne faut donc pas conclure que le stemming améliore nécessairement le pipeline spaCy sur la seule base de la comparaison historique UTF.

### 8.3 Comparaison synthétique

| Aspect | Ancienne branche UTF | Branche actuelle spaCy + Snowball |
|---|---|---|
| Tokenizer linguistique | UTFTokeniser de Terrier | spaCy `blank("fr")` |
| Stopwords | Liste française documentée, 157 mots | NLTK français, 157 mots observés |
| Stemming | FrenchSnowballStemmer de Terrier dans la configuration avec stemming | `SnowballStemmer("french")` de NLTK |
| Normalisation | Pipeline UTF Terrier, minuscules ; accents conservés | `token.text.lower()`, accents conservés par défaut |
| Filtre `token.is_alpha` | Non documenté comme étape distincte | Oui ; élimine ponctuation, nombres, domaines et tokens mixtes |
| Transmission à Terrier | Tokenisation/traitement dans Terrier | Termes prétraités transmis sous forme de texte séparé par espaces ; tokenizer whitespace utilisé uniquement pour la séparation technique |
| MAP de référence disponible | 0.223090 avec Snowball ; 0.211972 sans stemming (historique) | 0.219654 avec Snowball, paramètres 1.2 / 0.75 |

Les chiffres ne doivent pas être lus comme un benchmark parfaitement contrôlé : les pipelines, règles de filtrage et traitements des requêtes ont évolué. La comparaison décrit l'évolution du projet et les expériences effectivement réalisées.

---

## 9. Difficultés rencontrées et solutions

| Difficulté | Cause identifiée | Solution / observation |
|---|---|---|
| `Unable to find JAVA_HOME` | Java installé, mais non visible par PyTerrier dans la session | Définition de `JAVA_HOME` et mise à jour de `PATH` |
| Confusion PowerShell / Python | Instructions Python saisies directement dans PowerShell | Déplacer le code dans des fichiers `.py` ou utiliser `python -c` |
| Paramètre `meta_fields` non reconnu | Différence d'API dans PyTerrier 1.1.2 | Utiliser les paramètres pris en charge par la version installée |
| Fichiers JSON nommés `.txt` | Le script recherchait initialement `*.json` | Lire les fichiers `*.txt` contenant du JSONL |
| Analyse Zipf/Heaps retournant zéro document | Mauvais motif de fichiers (`*.json`) | Adapter la lecture aux fichiers réellement nommés `*.txt` |
| Écart entre le compte regex de tokens et le compte Terrier | Les tokenizers et règles de séparation ne produisent pas les mêmes unités | Calculer les statistiques avec un tokenizer et un pipeline explicitement définis ; ne pas comparer des comptes issus de méthodes différentes sans explication |
| Merge du lexique échoué | `max.term.length=20` trop petit pour certains termes | Augmenter la capacité Terrier et tester avec des tokens longs |
| Index partiel de 1 286 documents | Un token de 102 caractères dépassait la limite de 100 ; une exception du générateur a traversé l'interface Java de manière non sûre | Utiliser une limite 256, compter les exclusions, capter l'erreur du générateur et contrôler les statistiques finales |
| `getProperty()` avec mauvais nombre d'arguments | Surcharge Java appelée avec un seul argument | Utiliser `getProperty("max.term.length", "")` |
| Indentation Python incorrecte | Bloc recopié avec une indentation incohérente | Remplacer le bloc complet avec une indentation homogène |
| Requêtes sans tokens | Deux domaines Web ne satisfont pas `token.is_alpha` | Les détecter, les documenter et ne pas les retirer silencieusement |
| MAP très faible lors de la première grille | Documents prétraités, requêtes non prétraitées | Appliquer `preprocess_text()` aux requêtes avec `pt.rewrite.tokenise()` |
| Warnings Java/Zstandard | Avertissements d'accès natif de Java | Non bloquants lors des tests réussis ; à distinguer d'une exception réelle |

### 9.1 Warnings Java

Le message `A restricted method in java.lang.System has been called` associé à Zstandard a été observé pendant les tests d'indexation et de recherche. Dans les exécutions réussies documentées, il n'a pas empêché la création de l'index ni l'exécution de BM25. Il s'agit d'un warning, pas à lui seul d'un échec.

### 9.2 Échec du premier index spaCy

Une première version construisait des dictionnaires de fréquences par document et les transmettait via `toks_indexer()`. Le merge du lexique a échoué sur des termes dépassant la capacité de longueur par défaut de Terrier. Cet index est incomplet et ne doit pas être réutilisé.

La conception stabilisée a ensuite transmis à l'indexeur standard une chaîne contenant les tokens déjà prétraités. Les tests progressifs ont confirmé que le compte de documents et le compte de tokens calculé en Python correspondaient aux statistiques Terrier sur 10 000 et 100 000 documents.

---

## 10. Exploration statistique du corpus : état

Le cahier des charges prévoit une exploration lexicale et des visualisations : fréquences des termes, longueur des documents, TTR, MATTR ou MTLD, document frequency, hapax, loi de Zipf, loi de Heaps, TF-IDF et termes discriminants.

Des tentatives ont été lancées, mais les résultats finaux cohérents ne sont pas encore consolidés dans les artefacts contrôlés :

- une première exécution Zipf/Heaps a retourné zéro document parce que le script cherchait des fichiers `.json`, alors que les fichiers disponibles étaient des `.txt` contenant du JSONL ;
- une analyse ultérieure fondée sur une regex a produit un nombre de tokens différent des statistiques Terrier ; cette différence reflète des tokenisations différentes et ne doit pas être masquée ;
- les graphiques et paramètres finaux de Zipf/Heaps doivent être recalculés à partir d'un pipeline documenté, idéalement le même prétraitement que celui utilisé pour l'index final.

Ne pas présenter des valeurs Zipf/Heaps comme définitives tant que le tokenizer, le filtre, les stopwords, le stemming et le traitement des documents vides ne sont pas identiques à ceux annoncés dans la méthode.

---

## 11. Arborescence conseillée du dépôt

```text
team0/
├── README.md
├── preprocessing.py
├── build_index.py
├── eval.py
├── check_test_index.py          # test / validation locale
├── inspect_empty_queries.py     # diagnostic des deux requêtes URL
├── .gitignore
├── .venv/                        # local uniquement, non versionné
└── results/
    ├── evaluation_bm25_spacy_snowball.csv
    ├── queries_vides_apres_preprocessing.csv
    ├── indexing_report_spacy_final.json  # si généré par build_index.py
    ├── longeval_french_index_spacy_final/ # local uniquement, ne pas versionner
    └── test_*/                            # index de test, local uniquement
```

Les scripts de diagnostic ponctuels (`count_source.py`, `check_pipeline_count.py`, tests synthétiques) peuvent être conservés dans un dossier `tests/` ou `scripts/dev/` s'ils sont encore utiles, mais ils ne sont pas nécessaires à l'exécution normale de l'infrastructure.

---

## 12. Partage, Git et reproductibilité

Le cahier des charges demande de documenter les scripts et de partager l'infrastructure validée en lecture seule avec les équipes utilisatrices. Il précise aussi que le corpus et l'index complet ne doivent pas être publiés dans le dépôt Git.

Exemple de `.gitignore` :

```gitignore
# Environnements Python
.venv/
__pycache__/
*.py[cod]

# Données LongEval et données locales
LongEval Train Collection/
data/

# Index Terrier et fichiers temporaires
results/longeval_french_index_spacy_final/
results/test_*/
*.fsarrayfile
*.fsomapfile
*.zdata
*.idx

# Secrets
.env
secrets/

# Cache et logs temporaires
.pytest_cache/
*.log
```

Les fichiers de résultats agrégés et les rapports peuvent être versionnés si les règles du cours et les conditions de redistribution le permettent. Ne jamais ajouter une clé API, un fichier `.env`, le corpus complet, les qrels si leur redistribution n'est pas autorisée, ni l'index complet.

Pour une reproduction, archiver au minimum :

- les versions Python, PyTerrier, Terrier, Java, spaCy, NLTK et pandas ;
- le code exact de `preprocessing.py`, `build_index.py` et `eval.py` ;
- les paramètres BM25 ;
- le chemin et la version exacte du dataset ;
- les statistiques finales d'indexation ;
- les CSV d'évaluation et les logs de validation ;
- la date et la machine d'exécution.

---

## 13. Références

1. Cahier des charges du mini-projet, *Selective LLM-Based Query Expansion for French Information Retrieval* : sections 3.2–3.3 (corpus et infrastructure), 4.1 (exploration du français), 4.2 (prétraitement), 4.3 (indexation), 4.4 (BM25), 4.8–4.9 (évaluation et coût).  
2. CLEF LongEval — données 2024 : <https://clef-longeval.github.io/2024/data/>.  
3. PyTerrier — indexation Terrier : <https://pyterrier.readthedocs.io/en/latest/terrier/indexing.html>.  
4. PyTerrier — retrieval Terrier : <https://pyterrier.readthedocs.io/en/latest/terrier/retrieval.html>.

---

## 14. État des éléments à finaliser

Avant de déclarer le package Team 0 définitivement prêt à être transmis, compléter ou archiver les éléments suivants :

- [ ] Copier dans ce README les statistiques exactes (tokens, termes, postings) de l'index spaCy final complet.
- [ ] Conserver le log vérifiant la présence des 6 330 `docno` des qrels dans cet index final.
- [ ] Enregistrer les versions exactes de spaCy, NLTK et pandas dans `requirements.txt` ou un fichier de verrouillage.
- [ ] Conserver les CSV historiques d'origine pour l'expérience UTF avec et sans Snowball, si disponibles.
- [ ] Produire et valider l'étude finale Zipf/Heaps avec un tokenizer clairement défini.
- [ ] Conserver le `smoke_test.md` final avec les résultats de lecture, indexation, retrieval et correspondance qrels.

Tant que ces éléments ne sont pas tous documentés, les résultats explicitement marqués comme historiques ou à compléter ne doivent pas être présentés comme des mesures finales vérifiées.


## 15. Note de validation avant remise

La présence d'un fichier ou d'un graphique dans le dépôt ne constitue pas, à elle seule, une preuve de validation. Avant remise, exécuter le smoke test sur `results/longeval_french_index_spacy_final`, vérifier les 6 330 identifiants `docno` des qrels sur cet index, puis reporter les statistiques exactes de l'index. Ne pas réutiliser les valeurs de l'ancienne branche UTF pour décrire la branche spaCy + Snowball.

L'analyse Zipf/Heaps doit préciser son unité lexicale. Le script corrigé fourni avec ce dépôt applique `preprocessing.py` (spaCy + stopwords NLTK + Snowball) aux documents. Ses courbes décrivent donc le vocabulaire prétraité, et non le texte brut. Les statistiques issues d'une regex sur le texte brut ne sont pas directement comparables aux statistiques Terrier.
