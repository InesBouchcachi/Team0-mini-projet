"""
Analyse Zipf/Heaps avec le même prétraitement que l'index spaCy + NLTK + Snowball.

Exécution depuis la racine du projet :
    python analyse_zipf_heaps.py

Dépendances : preprocessing.py, spaCy, NLTK, matplotlib.
Le script importe `nlp` et `preprocess_doc` depuis preprocessing.py pour éviter
de réimplémenter une seconde version du pipeline linguistique.
Les courbes décrivent le vocabulaire APRÈS prétraitement, pas le texte brut.
"""
import csv
import math
import json
from pathlib import Path
from collections import Counter

import matplotlib.pyplot as plt
from preprocessing import nlp, preprocess_doc

CORPUS_PATH = Path(
    r"C:\Users\DELL\Downloads\LongEval Train Collection"
    r"\LongEval Train Collection\2023_01\French\Documents\Json"
)
OUTPUT_PATH = Path("results/statistiques_corpus_spacy_snowball")
OUTPUT_PATH.mkdir(parents=True, exist_ok=True)

CHECKPOINT_DOCS = 10_000
MAX_DOCS = None  # Mettre un entier pour un test rapide, None pour tout le corpus.

term_frequencies = Counter()
heaps_data = []
total_tokens = 0
total_documents = 0
empty_after_preprocessing = 0
document_lengths = []
top_docs_ttr = []

files = sorted(CORPUS_PATH.glob("*.txt"))
if not files:
    raise FileNotFoundError(f"Aucun fichier *.txt trouvé dans {CORPUS_PATH}")

print(f"Fichiers JSONL trouvés : {len(files)}")

for file_path in files:
    print(f"Traitement : {file_path.name}")
    with file_path.open("r", encoding="utf-8") as f:
        for line_number, line in enumerate(f, start=1):
            if not line.strip():
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"JSON invalide : {file_path}:{line_number}") from exc

            docs = obj if isinstance(obj, list) else [obj]
            for document in docs:
                if not isinstance(document, dict):
                    continue
                text = document.get("contents", "")
                if not isinstance(text, str):
                    continue

                # Même tokenizer et même fonction que le pipeline d'indexation.
                doc = nlp.make_doc(text)
                tokens = preprocess_doc(doc)

                total_documents += 1
                if not tokens:
                    empty_after_preprocessing += 1
                doc_len = len(tokens)
                document_lengths.append(doc_len)
                total_tokens += doc_len
                term_frequencies.update(tokens)

                if doc_len:
                    # TTR documentaire ; agrégé descriptivement sur les documents.
                    top_docs_ttr.append(len(set(tokens)) / doc_len)

                if total_documents % CHECKPOINT_DOCS == 0:
                    heaps_data.append((total_tokens, len(term_frequencies)))
                    print(
                        f"Documents={total_documents:,} | Tokens={total_tokens:,} "
                        f"| Vocabulaire={len(term_frequencies):,}"
                    )

                if MAX_DOCS is not None and total_documents >= MAX_DOCS:
                    break
            if MAX_DOCS is not None and total_documents >= MAX_DOCS:
                break
    if MAX_DOCS is not None and total_documents >= MAX_DOCS:
        break

if total_documents == 0 or total_tokens == 0 or not term_frequencies:
    raise RuntimeError("Aucun token exploitable : vérifier les chemins et preprocessing.py.")

if not heaps_data or heaps_data[-1][0] != total_tokens:
    heaps_data.append((total_tokens, len(term_frequencies)))

# Statistiques globales
sorted_terms = term_frequencies.most_common()
frequencies = sorted(term_frequencies.values(), reverse=True)
hapax = sum(1 for _, freq in sorted_terms if freq == 1)
lengths_sorted = sorted(document_lengths)

def percentile(values, p):
    if not values:
        return 0
    idx = round((len(values) - 1) * p)
    return values[idx]

with (OUTPUT_PATH / "corpus_statistics.csv").open("w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["metric", "value"])
    w.writerows([
        ["documents", total_documents],
        ["tokens_after_preprocessing", total_tokens],
        ["vocabulary_size", len(term_frequencies)],
        ["empty_documents_after_preprocessing", empty_after_preprocessing],
        ["hapax_legomena", hapax],
        ["mean_document_length", sum(document_lengths) / len(document_lengths)],
        ["min_document_length", min(document_lengths)],
        ["median_document_length", percentile(lengths_sorted, 0.50)],
        ["max_document_length", max(document_lengths)],
        ["mean_document_ttr", sum(top_docs_ttr) / len(top_docs_ttr) if top_docs_ttr else 0],
    ])

with (OUTPUT_PATH / "top20_terms.csv").open("w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["term", "frequency"])
    w.writerows(sorted_terms[:20])

# Zipf
zipf_rows = [(rank, freq) for rank, freq in enumerate(frequencies, start=1)]
with (OUTPUT_PATH / "zipf_data.csv").open("w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["rank", "frequency"])
    w.writerows(zipf_rows)

step = max(1, len(zipf_rows) // 100_000)
plt.figure(figsize=(10, 6))
plt.loglog([r for r, _ in zipf_rows][::step], frequencies[::step])
plt.xlabel("Rang du terme (échelle logarithmique)")
plt.ylabel("Fréquence (échelle logarithmique)")
plt.title("Loi de Zipf — LongEval French (spaCy + Snowball)")
plt.grid(True, which="both", linestyle="--", alpha=0.35)
plt.tight_layout()
plt.savefig(OUTPUT_PATH / "zipf_law.png", dpi=300)
plt.close()

# Heaps : ajustement log(V) = log(K) + beta*log(N)
with (OUTPUT_PATH / "heaps_data.csv").open("w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["total_tokens", "vocabulary_size"])
    w.writerows(heaps_data)

xs = [math.log(n) for n, v in heaps_data if n > 0 and v > 0]
ys = [math.log(v) for n, v in heaps_data if n > 0 and v > 0]
if len(xs) < 2:
    raise RuntimeError("Pas assez de points Heaps pour estimer beta.")
mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
denom = sum((x - mx) ** 2 for x in xs)
if denom == 0:
    raise RuntimeError("Impossible d'estimer beta : abscisses identiques.")
beta = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / denom
k = math.exp(my - beta * mx)

x_values = [n for n, v in heaps_data]
y_values = [v for n, v in heaps_data]
plt.figure(figsize=(10, 6))
plt.loglog(x_values, y_values, label="Vocabulaire observé")
plt.loglog(x_values, [k * n ** beta for n in x_values],
           "--", label=f"Ajustement : K={k:.3f}, beta={beta:.3f}")
plt.xlabel("Nombre cumulé de tokens prétraités (échelle logarithmique)")
plt.ylabel("Taille du vocabulaire (échelle logarithmique)")
plt.title("Loi de Heaps — LongEval French (spaCy + Snowball)")
plt.legend()
plt.grid(True, which="both", linestyle="--", alpha=0.35)
plt.tight_layout()
plt.savefig(OUTPUT_PATH / "heaps_law.png", dpi=300)
plt.close()

print("\nAnalyse terminée.")
print(f"Documents : {total_documents:,}")
print(f"Tokens prétraités : {total_tokens:,}")
print(f"Termes uniques : {len(term_frequencies):,}")
print(f"Hapax : {hapax:,}")
print(f"K = {k:.5f} ; beta = {beta:.5f}")
print(f"Résultats : {OUTPUT_PATH.resolve()}")
