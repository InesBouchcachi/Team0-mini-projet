
import spacy
from nltk.corpus import stopwords
from nltk.stem.snowball import SnowballStemmer


# Limite maximale des termes
MAX_TERM_LENGTH = 256

# Tokenizer français spaCy
nlp = spacy.blank("fr")

# Stopwords français
FRENCH_STOPWORDS = set(stopwords.words("french"))

# Stemmer Snowball français
stemmer = SnowballStemmer("french")


def preprocess_doc(doc, stats=None):
    """
    Prétraitement :
    1. Tokenisation spaCy.
    2. Suppression des tokens non alphabétiques.
    3. Lowercase.
    4. Suppression des stopwords français.
    5. Stemming Snowball.
    6. Exclusion des tokens dépassant MAX_TERM_LENGTH.
    """

    tokens = []

    for token in doc:

        if not token.is_alpha:
            continue

        word = token.text.lower()

        if word in FRENCH_STOPWORDS:
            continue

        word = stemmer.stem(word)

        if not word:
            continue

        # Écarter uniquement les tokens anormalement longs
        if len(word) > MAX_TERM_LENGTH:

            if stats is not None:
                stats["long_tokens_removed"] += 1

                if len(stats["long_token_examples"]) < 10:
                    stats["long_token_examples"].append(
                        (word, len(word))
                    )

            continue

        tokens.append(word)

    return tokens


def preprocess_text(text):
    """
    Même prétraitement pour les requêtes.
    """

    if not isinstance(text, str):
        raise TypeError("The input must be a string.")

    doc = nlp.make_doc(text)

    return preprocess_doc(doc)
