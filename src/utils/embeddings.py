"""
Utilities for generating and managing text embeddings.

Uses sentence-transformers for local embedding generation.
"""

import logging
from typing import List, Union
import numpy as np
from functools import lru_cache

logger = logging.getLogger(__name__)


# Using a simple approach for MVP - can be enhanced with sentence-transformers later
class EmbeddingGenerator:
    """
    Generate embeddings for text using a simple TF-IDF approach.

    For MVP, this uses scikit-learn's TF-IDF. For production, consider
    using sentence-transformers or Claude's embedding API when available.
    """

    def __init__(self):
        """Initialize the embedding generator."""
        from sklearn.feature_extraction.text import TfidfVectorizer

        self.vectorizer = TfidfVectorizer(
            max_features=1000,
            ngram_range=(1, 3),
            stop_words='english',
            lowercase=True,
            min_df=1
        )
        self.is_fitted = False
        self.logger = logging.getLogger(__name__)

    def fit(self, texts: List[str]) -> None:
        """
        Fit the vectorizer on a corpus of texts.

        Args:
            texts: List of text strings to fit on
        """
        self.logger.info(f"Fitting vectorizer on {len(texts)} documents")
        self.vectorizer.fit(texts)
        self.is_fitted = True

    def generate_embedding(self, text: str) -> np.ndarray:
        """
        Generate embedding for a single text.

        Args:
            text: Input text

        Returns:
            Embedding vector as numpy array
        """
        if not self.is_fitted:
            # If not fitted, fit on this single text
            self.fit([text])

        embedding = self.vectorizer.transform([text]).toarray()[0]
        return embedding

    def generate_embeddings(self, texts: List[str]) -> np.ndarray:
        """
        Generate embeddings for multiple texts.

        Args:
            texts: List of input texts

        Returns:
            Matrix of embedding vectors
        """
        if not self.is_fitted:
            self.fit(texts)

        embeddings = self.vectorizer.transform(texts).toarray()
        return embeddings

    def update_vocabulary(self, texts: List[str]) -> None:
        """
        Update the vocabulary with new texts.

        Args:
            texts: New texts to add to vocabulary
        """
        if not self.is_fitted:
            self.fit(texts)
        else:
            # Refit with expanded corpus
            self.logger.info(f"Updating vocabulary with {len(texts)} new documents")
            # This is a simple approach - in production, use incremental learning
            self.fit(texts)


# Global embedding generator instance
_embedding_generator: EmbeddingGenerator = None


def get_embedding_generator() -> EmbeddingGenerator:
    """Get or create global embedding generator instance."""
    global _embedding_generator
    if _embedding_generator is None:
        _embedding_generator = EmbeddingGenerator()
    return _embedding_generator


def generate_tender_embedding(tender_data: dict) -> np.ndarray:
    """
    Generate embedding for a tender.

    Combines title, description, and other relevant fields.

    Args:
        tender_data: Tender data dictionary

    Returns:
        Embedding vector
    """
    # Combine relevant fields
    text_parts = []

    if 'title' in tender_data and tender_data['title']:
        # Title is more important - repeat it
        text_parts.append(tender_data['title'])
        text_parts.append(tender_data['title'])

    if 'description' in tender_data and tender_data['description']:
        text_parts.append(tender_data['description'])

    if 'buyer_organization' in tender_data and tender_data['buyer_organization']:
        text_parts.append(tender_data['buyer_organization'])

    if 'cpv_descriptions' in tender_data and tender_data['cpv_descriptions']:
        if isinstance(tender_data['cpv_descriptions'], list):
            text_parts.extend(tender_data['cpv_descriptions'])

    combined_text = ' '.join(text_parts)

    generator = get_embedding_generator()
    return generator.generate_embedding(combined_text)


def generate_batch_embeddings(tender_list: List[dict]) -> np.ndarray:
    """
    Generate embeddings for a batch of tenders efficiently.

    Args:
        tender_list: List of tender dictionaries

    Returns:
        Matrix of embeddings
    """
    # Prepare texts
    texts = []
    for tender in tender_list:
        text_parts = []
        if 'title' in tender and tender['title']:
            text_parts.append(tender['title'])
            text_parts.append(tender['title'])  # Repeat for importance
        if 'description' in tender and tender['description']:
            text_parts.append(tender['description'])
        if 'buyer_organization' in tender and tender['buyer_organization']:
            text_parts.append(tender['buyer_organization'])
        texts.append(' '.join(text_parts))

    generator = get_embedding_generator()

    # Fit on the corpus if not already fitted
    if not generator.is_fitted:
        generator.fit(texts)

    return generator.generate_embeddings(texts)


@lru_cache(maxsize=1000)
def cached_embedding(text: str) -> tuple:
    """
    Generate embedding with caching.

    Args:
        text: Input text

    Returns:
        Embedding as tuple (for caching)
    """
    generator = get_embedding_generator()
    embedding = generator.generate_embedding(text)
    return tuple(embedding.tolist())


def clear_embedding_cache() -> None:
    """Clear the embedding cache."""
    cached_embedding.cache_clear()
