"""
Sparse keyword retrieval via TF-IDF (lexical half of hybrid search).

Complements dense embeddings so exact tokens (error codes, HTTP codes, product
names) are matched even when semantic similarity is ambiguous.
"""

from __future__ import annotations

import numpy as np
from scipy.sparse import csr_matrix
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def build_tfidf(texts: list[str]) -> tuple[TfidfVectorizer, csr_matrix]:
    """
    Fit a TF-IDF vectorizer on chunk texts.

    Uses unigrams and bigrams and strips accents so "conexión" matches
    "conexion".

    Args:
        texts: Chunk texts.

    Returns:
        Fitted vectorizer and the document-term matrix.
    """
    vectorizer = TfidfVectorizer(
        lowercase=True,
        strip_accents="unicode",
        ngram_range=(1, 2),
        min_df=1,
    )
    matrix = vectorizer.fit_transform(texts)
    return vectorizer, matrix


def sparse_scores(
    vectorizer: TfidfVectorizer,
    matrix: csr_matrix,
    query: str,
) -> np.ndarray:
    """
    Compute cosine similarity between a query and the TF-IDF matrix.

    Args:
        vectorizer: Fitted TF-IDF vectorizer.
        matrix: Document-term matrix from build_tfidf.
        query: Query string.

    Returns:
        1-D array of similarity scores, one per document.
    """
    query_vector = vectorizer.transform([query])
    return cosine_similarity(query_vector, matrix)[0]
