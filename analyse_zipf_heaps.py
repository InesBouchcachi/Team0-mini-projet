
import json
import re
import csv
import math
from pathlib import Path
from collections import Counter

import matplotlib.pyplot as plt


# Chemins
CORPUS_PATH = Path(
    r"C:\Users\DELL\Downloads\LongEval Train Collection\LongEval Train Collection\2023_01\French\Documents\Json"
)

OUTPUT_PATH = Path("results/statistiques_corpus")
OUTPUT_PATH.mkdir(parents=True, exist_ok=True)

# Tokenisation : mots alphabétiques, y compris les caractères accentués
TOKEN_PATTERN = re.compile(r"[^\W\d_]+", re.UNICODE)

# Fréquences des termes
term_frequencies = Counter()

# Données pour Heaps
heaps_data = []
total_tokens = 0
total_documents = 0
checkpoint = 10000


def process_document(document):
    global total_tokens, total_documents

    text = document.get("contents", "")

    if not isinstance(text, str):
        return

    tokens = TOKEN_PATTERN.findall(text.lower())

    term_frequencies.update(tokens)
    total_tokens += len(tokens)
    total_documents += 1

    if total_documents % checkpoint == 0:
        heaps_data.append((total_tokens, len(term_frequencies)))
        print(
            f"Documents : {total_documents:,} | "
            f"Tokens : {total_tokens:,} | "
            f"Vocabulaire : {len(term_frequencies):,}"
        )


# Parcours du corpus
json_files = sorted(CORPUS_PATH.glob("*.txt"))

print(f"Nombre de fichiers JSON : {len(json_files)}")

for file_path in json_files:
    print(f"\nTraitement : {file_path.name}")

    with open(file_path, "r", encoding="utf-8") as file:
        for line in file:
            if not line.strip():
                continue

            data = json.loads(line)

            # Les fichiers peuvent contenir une liste de documents
            if isinstance(data, list):
                for document in data:
                    process_document(document)

            elif isinstance(data, dict):
                process_document(data)


# Ajouter le dernier point pour Heaps
if not heaps_data or heaps_data[-1][0] != total_tokens:
    heaps_data.append((total_tokens, len(term_frequencies)))

print("\nAnalyse terminée.")
print(f"Documents : {total_documents:,}")
print(f"Tokens : {total_tokens:,}")
print(f"Termes uniques : {len(term_frequencies):,}")


# --------------------------------
# 1. LOI DE ZIPF
# --------------------------------

frequencies = sorted(term_frequencies.values(), reverse=True)

zipf_data = [
    (rank, frequency)
    for rank, frequency in enumerate(frequencies, start=1)
]

with open(OUTPUT_PATH / "zipf_data.csv", "w", newline="", encoding="utf-8") as file:
    writer = csv.writer(file)
    writer.writerow(["Rank", "Frequency"])
    writer.writerows(zipf_data)

ranks = [item[0] for item in zipf_data]
freqs = [item[1] for item in zipf_data]

# Sous-échantillonnage uniquement pour accélérer le tracé
step = max(1, len(ranks) // 100000)

plt.figure(figsize=(10, 6))
plt.loglog(ranks[::step], freqs[::step])
plt.xlabel("Rank (log scale)")
plt.ylabel("Term Frequency (log scale)")
plt.title("Zipf's Law - LongEval French Corpus")
plt.grid(True, which="both", linestyle="--", alpha=0.4)
plt.tight_layout()
plt.savefig(OUTPUT_PATH / "zipf_law.png", dpi=300)
plt.close()


# --------------------------------
# 2. LOI DE HEAPS
# --------------------------------

with open(OUTPUT_PATH / "heaps_data.csv", "w", newline="", encoding="utf-8") as file:
    writer = csv.writer(file)
    writer.writerow(["Total Tokens", "Vocabulary Size"])
    writer.writerows(heaps_data)

x = [point[0] for point in heaps_data]
y = [point[1] for point in heaps_data]

# Estimation de beta dans V(N) = K * N^beta
log_x = [math.log(value) for value in x if value > 0]
log_y = [math.log(value) for value in y if value > 0]

n = len(log_x)
mean_x = sum(log_x) / n
mean_y = sum(log_y) / n

beta = sum(
    (a - mean_x) * (b - mean_y)
    for a, b in zip(log_x, log_y)
) / sum((a - mean_x) ** 2 for a in log_x)

log_k = mean_y - beta * mean_x
k = math.exp(log_k)

plt.figure(figsize=(10, 6))
plt.loglog(x, y, label="Observed vocabulary")
plt.loglog(
    x,
    [k * value ** beta for value in x],
    linestyle="--",
    label=f"Heaps fit: V(N) = {k:.2f} × N^{beta:.3f}"
)
plt.xlabel("Total Number of Tokens (log scale)")
plt.ylabel("Vocabulary Size (log scale)")
plt.title("Heaps' Law - LongEval French Corpus")
plt.legend()
plt.grid(True, which="both", linestyle="--", alpha=0.4)
plt.tight_layout()
plt.savefig(OUTPUT_PATH / "heaps_law.png", dpi=300)
plt.close()

print("\nParamètres estimés de la loi de Heaps :")
print(f"K = {k:.4f}")
print(f"Beta = {beta:.4f}")

print(f"\nRésultats sauvegardés dans : {OUTPUT_PATH.resolve()}")
