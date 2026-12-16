
import json
import time
import traceback
from datetime import datetime
from pathlib import Path

import pandas as pd
import pyterrier as pt

from preprocessing import (
    nlp,
    preprocess_doc,
    MAX_TERM_LENGTH
)


# ============================================================
# CONFIGURATION FINALE
# ============================================================

CORPUS_PATH = Path(
    r"C:\Users\DELL\Downloads\LongEval Train Collection"
    r"\LongEval Train Collection\2023_01\French\Documents\Json"
)

# Nouveau dossier : ne pas écraser les index précédents
INDEX_PATH = Path("results/longeval_french_index_spacy_final")

REPORT_PATH = Path(
    "results/indexing_report_spacy_final.json"
)

EXPECTED_DOCUMENTS = 2_049_729

BATCH_SIZE = 1000
PROGRESS_INTERVAL = 50_000


# ============================================================
# LECTURE DES DOCUMENTS
# ============================================================

def iter_raw_documents():

    files = sorted(CORPUS_PATH.glob("*.txt"))

    if not files:
        raise FileNotFoundError(
            f"Aucun fichier trouvé dans {CORPUS_PATH}"
        )

    print("Nombre de fichiers JSONL :", len(files))

    for file_path in files:

        print(f"Lecture : {file_path.name}")

        with file_path.open("r", encoding="utf-8") as file:

            for line_number, line in enumerate(file, start=1):

                if not line.strip():
                    continue

                try:
                    data = json.loads(line)

                except json.JSONDecodeError as error:
                    raise ValueError(
                        f"JSON invalide dans {file_path}, "
                        f"ligne {line_number}"
                    ) from error

                documents = (
                    data if isinstance(data, list) else [data]
                )

                for document in documents:

                    if not isinstance(document, dict):
                        raise ValueError(
                            f"Document invalide dans {file_path}, "
                            f"ligne {line_number}"
                        )

                    docno = document.get("id")
                    text = document.get("contents", "")

                    if docno is None:
                        raise ValueError(
                            f"Document sans identifiant dans "
                            f"{file_path}, ligne {line_number}"
                        )

                    if not isinstance(text, str):
                        text = ""

                    yield text, str(docno)


# ============================================================
# PRETRAITEMENT ET GENERATION
# ============================================================

def iter_index_documents(stats):

    try:

        raw_documents = iter_raw_documents()

        for doc, docno in nlp.pipe(
            raw_documents,
            as_tuples=True,
            batch_size=BATCH_SIZE
        ):

            tokens = preprocess_doc(doc, stats)

            stats["documents"] += 1
            stats["tokens"] += len(tokens)

            if not tokens:
                stats["empty_documents"] += 1

            if stats["documents"] % PROGRESS_INTERVAL == 0:

                elapsed = time.perf_counter() - stats["start_time"]

                speed = (
                    stats["documents"] / elapsed
                    if elapsed > 0 else 0
                )

                print(
                    f"Documents préparés : "
                    f"{stats['documents']:,} | "
                    f"Tokens : {stats['tokens']:,} | "
                    f"Tokens longs écartés : "
                    f"{stats['long_tokens_removed']:,} | "
                    f"Vitesse moyenne : {speed:.1f} docs/s"
                )

            yield {
                "docno": docno,
                "text": " ".join(tokens)
            }

    except Exception as error:

        stats["error"] = (
            f"{type(error).__name__}: {error}"
        )

        stats["error_traceback"] = traceback.format_exc()

        print("\nERREUR DANS LE GÉNÉRATEUR.")
        print(stats["error"])
        print("Arrêt de la transmission à Terrier.")

        return


# ============================================================
# RAPPORT D'INDEXATION
# ============================================================

def save_report(stats, status, error=None):

    elapsed = time.perf_counter() - stats["start_time"]

    report = {
        "status": status,
        "timestamp": datetime.now().isoformat(
            timespec="seconds"
        ),
        "index_path": str(INDEX_PATH),
        "corpus_path": str(CORPUS_PATH),
        "expected_documents": EXPECTED_DOCUMENTS,
        "documents_processed": stats["documents"],
        "tokens_processed": stats["tokens"],
        "empty_documents": stats["empty_documents"],
        "long_tokens_removed": stats["long_tokens_removed"],
        "long_token_examples": stats["long_token_examples"],
        "max_term_length": MAX_TERM_LENGTH,
        "batch_size": BATCH_SIZE,
        "elapsed_seconds": round(elapsed, 2),
        "error": error or stats["error"],
        "error_traceback": stats["error_traceback"]
    }

    REPORT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with REPORT_PATH.open("w", encoding="utf-8") as file:

        json.dump(
            report,
            file,
            ensure_ascii=False,
            indent=4
        )

    print("\nRapport enregistré :", REPORT_PATH)


# ============================================================
# CONSTRUCTION DE L'INDEX FINAL
# ============================================================

def main():

    print("========== VÉRIFICATION INITIALE ==========")

    if not CORPUS_PATH.exists():
        raise FileNotFoundError(CORPUS_PATH)

    if INDEX_PATH.exists():
        raise FileExistsError(
            f"Le dossier existe déjà : {INDEX_PATH}. "
            "Ne réutilise pas un index précédent."
        )

    INDEX_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    REPORT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    stats = {
        "documents": 0,
        "tokens": 0,
        "empty_documents": 0,
        "long_tokens_removed": 0,
        "long_token_examples": [],
        "error": None,
        "error_traceback": None,
        "start_time": time.perf_counter()
    }

    # --------------------------------------------------------
    # INITIALISATION TERRIER
    # --------------------------------------------------------

    print("\nInitialisation de Terrier...")

    pt.java.init()

    pt.terrier.set_property(
        "max.term.length",
        str(MAX_TERM_LENGTH)
    )

    effective_length = (
        pt.terrier.J.ApplicationSetup.getProperty(
            "max.term.length",
            ""
        )
    )

    print("Maximum term length :", effective_length)

    if effective_length != str(MAX_TERM_LENGTH):
        raise RuntimeError(
            "Configuration max.term.length incorrecte."
        )

    # --------------------------------------------------------
    # CREATION DE L'INDEXEUR
    # --------------------------------------------------------

    index = pt.terrier.TerrierIndex(str(INDEX_PATH))

    indexer = index.indexer(
        meta={"docno": 64},
        text_attrs=["text"],
        tokeniser="whitespace",
        stemmer=None,
        stopwords=None,
        store_positions=False
    )

    # --------------------------------------------------------
    # INDEXATION COMPLETE
    # --------------------------------------------------------

    print("\n========== INDEXATION COMPLETE ==========")

    print(
        f"Documents attendus : "
        f"{EXPECTED_DOCUMENTS:,}"
    )

    documents = iter_index_documents(stats)

    try:

        indexer.index(documents)

    except Exception as error:

        error_message = (
            f"{type(error).__name__}: {error}"
        )

        print("\nÉCHEC DE L'INDEXATION TERRIER.")
        print(error_message)

        save_report(
            stats,
            status="FAILED",
            error=error_message
        )

        raise

    # --------------------------------------------------------
    # ERREUR DU GENERATEUR
    # --------------------------------------------------------

    if stats["error"] is not None:

        print("\n========== INDEXATION INTERROMPUE ==========")

        save_report(
            stats,
            status="FAILED"
        )

        raise RuntimeError(
            "Erreur de lecture ou de prétraitement. "
            "L'index est incomplet et ne doit pas être utilisé."
        )

    # --------------------------------------------------------
    # VALIDATION DU NOMBRE DE DOCUMENTS
    # --------------------------------------------------------

    print("\n========== STATISTIQUES DU PRETRAITEMENT ==========")

    print("Documents préparés :", stats["documents"])
    print("Tokens conservés :", stats["tokens"])
    print("Documents vides :", stats["empty_documents"])
    print(
        "Tokens longs écartés :",
        stats["long_tokens_removed"]
    )

    if stats["documents"] != EXPECTED_DOCUMENTS:

        save_report(
            stats,
            status="FAILED"
        )

        raise RuntimeError(
            f"Nombre de documents incorrect : "
            f"{stats['documents']} au lieu de "
            f"{EXPECTED_DOCUMENTS}."
        )

    # --------------------------------------------------------
    # VALIDATION TERRIER
    # --------------------------------------------------------

    print("\n========== VALIDATION DE L'INDEX ==========")

    properties_file = INDEX_PATH / "data.properties"

    if not properties_file.exists():

        save_report(stats, status="FAILED")

        raise RuntimeError(
            "data.properties absent. Index incomplet."
        )

    properties = properties_file.read_text(
        encoding="utf-8"
    )

    if f"max.term.length={MAX_TERM_LENGTH}" not in properties:

        save_report(stats, status="FAILED")

        raise RuntimeError(
            "La propriété max.term.length enregistrée est incorrecte."
        )

    final_index = pt.terrier.TerrierIndex(
        str(INDEX_PATH)
    )

    index_stats = final_index.collection_statistics()

    print(index_stats)

    indexed_documents = int(
        index_stats.getNumberOfDocuments()
    )

    indexed_tokens = int(
        index_stats.getNumberOfTokens()
    )

    indexed_terms = int(
        index_stats.getNumberOfUniqueTerms()
    )

    indexed_postings = int(
        index_stats.getNumberOfPostings()
    )

    # Documents
    if indexed_documents != EXPECTED_DOCUMENTS:

        save_report(stats, status="FAILED")

        raise RuntimeError(
            f"Documents indexés : {indexed_documents}. "
            f"Attendu : {EXPECTED_DOCUMENTS}."
        )

    # Tokens
    if indexed_tokens != stats["tokens"]:

        save_report(stats, status="FAILED")

        raise RuntimeError(
            f"Tokens indexés : {indexed_tokens}. "
            f"Tokens prétraités : {stats['tokens']}."
        )

    if indexed_terms <= 0 or indexed_postings <= 0:

        save_report(stats, status="FAILED")

        raise RuntimeError(
            "Lexique ou postings vides."
        )

    # --------------------------------------------------------
    # TEST BM25
    # --------------------------------------------------------

    print("\n========== TEST DE RECHERCHE BM25 ==========")

    first_term = None

    for term, entry in final_index.lexicon():
        first_term = str(term)
        break

    if first_term is None:

        save_report(stats, status="FAILED")

        raise RuntimeError("Lexique vide.")

    topics = pd.DataFrame([
        {
            "qid": "test",
            "query": first_term
        }
    ])

    results = final_index.bm25(
        k1=1.2,
        b=0.75,
        num_results=5
    ).transform(topics)

    print(results[["qid", "docno", "score"]])

    if results.empty:

        save_report(stats, status="FAILED")

        raise RuntimeError(
            "La recherche BM25 ne retourne aucun résultat."
        )

    # --------------------------------------------------------
    # SUCCES FINAL
    # --------------------------------------------------------

    print("\n========== INDEX FINAL VALIDÉ ==========")

    print("Documents :", indexed_documents)
    print("Tokens :", indexed_tokens)
    print("Termes uniques :", indexed_terms)
    print("Postings :", indexed_postings)

    print("\nIndex :", INDEX_PATH)

    save_report(
        stats,
        status="SUCCESS"
    )

    print("\nSUCCÈS : INDEXATION COMPLETE ET VALIDÉE.")


if __name__ == "__main__":
    main()
