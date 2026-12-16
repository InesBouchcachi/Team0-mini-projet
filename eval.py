
import re
import html
from pathlib import Path

import pandas as pd
import pyterrier as pt

from preprocessing import preprocess_text


# ============================================================
# CONFIGURATION
# ============================================================

DATA_DIR = Path(
    r"C:\Users\DELL\Downloads\LongEval Train Collection"
    r"\LongEval Train Collection\2023_01\French"
)

INDEX_PATH = Path(
    "results/longeval_french_index_spacy_final"
)

QUERIES_PATH = DATA_DIR / "Queries" / "train.trec"
QRELS_PATH = DATA_DIR / "Qrels" / "train.txt"

RESULTS_DIR = Path("results")
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_PATH = (
    RESULTS_DIR / "evaluation_bm25_spacy_snowball.csv"
)

EMPTY_QUERIES_PATH = (
    RESULTS_DIR / "queries_vides_apres_preprocessing.csv"
)

EXPECTED_INDEX_DOCUMENTS = 2_049_729


# ============================================================
# 1. CHARGEMENT DES REQUÊTES
# ============================================================

def load_queries(path):

    text = path.read_text(encoding="utf-8")
    topics = []

    blocks = re.findall(
        r"<top>(.*?)</top>",
        text,
        re.DOTALL | re.IGNORECASE
    )

    for block in blocks:

        qid_match = re.search(
            r"<num>\s*(.*?)\s*</num>",
            block,
            re.DOTALL | re.IGNORECASE
        )

        query_match = re.search(
            r"<title>\s*(.*?)\s*</title>",
            block,
            re.DOTALL | re.IGNORECASE
        )

        if not qid_match or not query_match:
            continue

        qid = html.unescape(
            qid_match.group(1)
        ).strip()

        qid = re.sub(
            r"(?i)^number\s*:\s*",
            "",
            qid
        ).strip().split()[0]

        query = html.unescape(
            query_match.group(1)
        ).strip()

        query = re.sub(r"\s+", " ", query)

        topics.append({
            "qid": qid,
            "query": query
        })

    topics = pd.DataFrame(
        topics,
        columns=["qid", "query"]
    )

    if topics.empty:
        raise ValueError("Aucune requête trouvée.")

    if topics["qid"].duplicated().any():
        raise ValueError("QIDs dupliqués.")

    return topics


# ============================================================
# 2. CHARGEMENT DES QRELS
# ============================================================

def load_qrels(path):

    qrels = pd.read_csv(
        path,
        sep=r"\s+",
        header=None,
        names=["qid", "iteration", "docno", "label"],
        dtype={
            "qid": str,
            "iteration": str,
            "docno": str,
            "label": int
        }
    )

    qrels = qrels[["qid", "docno", "label"]]

    if qrels.empty:
        raise ValueError("Qrels vides.")

    if qrels.duplicated(["qid", "docno"]).any():
        raise ValueError("Qrels dupliqués.")

    return qrels


# ============================================================
# 3. VALIDATION DES DONNÉES
# ============================================================

def validate_data(topics, qrels):

    topic_qids = set(topics["qid"])
    qrels_qids = set(qrels["qid"])

    missing_qrels = topic_qids - qrels_qids
    missing_topics = qrels_qids - topic_qids

    print("\n========== VALIDATION DES DONNÉES ==========")

    print("Nombre de requêtes :", len(topics))
    print("Nombre de QIDs uniques :", topics["qid"].nunique())
    print("Nombre de qrels :", len(qrels))
    print("Documents distincts dans les qrels :",
          qrels["docno"].nunique())

    print("Requêtes sans qrels :", len(missing_qrels))
    print("Qrels sans requête :", len(missing_topics))

    if missing_qrels or missing_topics:
        raise ValueError("Incohérence entre les QIDs.")

    print("Correspondance des QIDs : OK")


# ============================================================
# 4. VÉRIFICATION DU PRÉTRAITEMENT DES REQUÊTES
# ============================================================

def check_query_preprocessing(topics):

    print("\n========== PRÉTRAITEMENT DES REQUÊTES ==========")

    empty_queries = []

    for _, row in topics.iterrows():

        tokens = preprocess_text(row["query"])

        if not tokens:
            empty_queries.append({
                "qid": row["qid"],
                "query": row["query"]
            })

    print("Total des requêtes :", len(topics))
    print("Requêtes sans tokens :", len(empty_queries))

    if empty_queries:

        print("\nWARNING : requêtes sans tokens :")

        for query in empty_queries:
            print(
                query["qid"],
                ":",
                query["query"]
            )

        print(
            "\nCes requêtes seront conservées dans "
            "l'évaluation, sans termes de recherche."
        )

        pd.DataFrame(empty_queries).to_csv(
            EMPTY_QUERIES_PATH,
            index=False
        )

    else:
        print("Toutes les requêtes contiennent des tokens.")

    example = topics.iloc[0]

    print("\nExemple de traitement :")
    print("Original :", example["query"])
    print("Prétraité :", preprocess_text(example["query"]))

    return empty_queries


# ============================================================
# 5. CHARGEMENT DE L'INDEX
# ============================================================

def load_index():

    print("\n========== CHARGEMENT DE L'INDEX ==========")

    if not INDEX_PATH.exists():
        raise FileNotFoundError(INDEX_PATH)

    index = pt.terrier.TerrierIndex(str(INDEX_PATH))

    if not index.built():
        raise RuntimeError("Index non construit.")

    stats = index.collection_statistics()

    print("Chemin :", INDEX_PATH)
    print(stats)

    documents = int(stats.getNumberOfDocuments())

    if documents != EXPECTED_INDEX_DOCUMENTS:
        raise RuntimeError(
            f"Index incorrect : {documents} documents "
            f"au lieu de {EXPECTED_INDEX_DOCUMENTS}."
        )

    print("Index complet confirmé.")

    return index


# ============================================================
# 6. ÉVALUATION BM25
# ============================================================

def run_bm25_experiment(index, topics, qrels):

    query_preprocessor = pt.rewrite.tokenise(
        preprocess_text,
        matchop=True
    )

    parameters = [
        (0.8, 0.65),
        (0.8, 0.75),
        (0.8, 0.85),

        (1.0, 0.65),
        (1.0, 0.75),
        (1.0, 0.85),

        (1.2, 0.65),
        (1.2, 0.75),
        (1.2, 0.85),

        (1.5, 0.65),
        (1.5, 0.75),
        (1.5, 0.85)
    ]

    systems = []
    names = []

    for k1, b in parameters:

        bm25 = index.bm25(
            k1=k1,
            b=b,
            num_results=1000
        )

        system = query_preprocessor >> bm25

        systems.append(system)

        names.append(
            f"BM25_k1_{k1}_b_{b}"
        )

    print("\n========== ÉVALUATION BM25 ==========")

    evaluation = pt.Experiment(
        systems,
        topics,
        qrels,
        eval_metrics=[
            "P_5",
            "P_10",
            "P_100",
            "recall_5",
            "recall_10",
            "recall_100",
            "map",
            "ndcg_cut_5",
            "ndcg_cut_10",
            "ndcg_cut_100",
            "recip_rank"
        ],
        names=names,
        batch_size=50,
        verbose=True
    )

    return evaluation


# ============================================================
# 7. PROGRAMME PRINCIPAL
# ============================================================

def main():

    pt.java.init()

    print("\nChargement des requêtes...")
    topics = load_queries(QUERIES_PATH)

    print("\nChargement des qrels...")
    qrels = load_qrels(QRELS_PATH)

    validate_data(topics, qrels)

    empty_queries = check_query_preprocessing(topics)

    index = load_index()

    evaluation = run_bm25_experiment(
        index,
        topics,
        qrels
    )

    print("\n========== RÉSULTATS BM25 ==========")

    print(evaluation.to_string(index=False))

    evaluation.to_csv(
        OUTPUT_PATH,
        index=False
    )

    print("\nRésultats sauvegardés :", OUTPUT_PATH)

    print("\nNombre de requêtes évaluées :", len(topics))
    print("Nombre de requêtes sans tokens :", len(empty_queries))


if __name__ == "__main__":
    main()
