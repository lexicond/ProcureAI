"""
Utilities for calculating similarity between tenders.

Provides various similarity metrics including cosine similarity,
Jaccard similarity, and combined hybrid approaches.
"""

import logging
from typing import List, Tuple, Dict, Any
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity

logger = logging.getLogger(__name__)


def calculate_cosine_similarity(embedding_a: np.ndarray, embedding_b: np.ndarray) -> float:
    """
    Calculate cosine similarity between two embeddings.

    Args:
        embedding_a: First embedding vector
        embedding_b: Second embedding vector

    Returns:
        Similarity score (0.0 to 1.0)
    """
    # Ensure embeddings are 2D
    if embedding_a.ndim == 1:
        embedding_a = embedding_a.reshape(1, -1)
    if embedding_b.ndim == 1:
        embedding_b = embedding_b.reshape(1, -1)

    similarity = cosine_similarity(embedding_a, embedding_b)[0][0]
    return float(similarity)


def calculate_pairwise_similarities(embeddings: np.ndarray) -> np.ndarray:
    """
    Calculate pairwise cosine similarities for a matrix of embeddings.

    Args:
        embeddings: Matrix of embeddings (n_samples, n_features)

    Returns:
        Similarity matrix (n_samples, n_samples)
    """
    return cosine_similarity(embeddings)


def jaccard_similarity(set_a: set, set_b: set) -> float:
    """
    Calculate Jaccard similarity between two sets.

    Args:
        set_a: First set
        set_b: Second set

    Returns:
        Similarity score (0.0 to 1.0)
    """
    if not set_a and not set_b:
        return 1.0
    if not set_a or not set_b:
        return 0.0

    intersection = len(set_a.intersection(set_b))
    union = len(set_a.union(set_b))

    return intersection / union if union > 0 else 0.0


def keyword_overlap_score(text_a: str, text_b: str) -> float:
    """
    Calculate keyword overlap score between two texts.

    Args:
        text_a: First text
        text_b: Second text

    Returns:
        Overlap score (0.0 to 1.0)
    """
    # Convert to lowercase and split into words
    words_a = set(text_a.lower().split())
    words_b = set(text_b.lower().split())

    # Remove common stop words (simple approach)
    stop_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
                  'of', 'with', 'by', 'from', 'as', 'is', 'was', 'are', 'were', 'been',
                  'be', 'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would',
                  'should', 'could', 'may', 'might', 'must', 'can'}

    words_a = words_a - stop_words
    words_b = words_b - stop_words

    return jaccard_similarity(words_a, words_b)


def calculate_tender_similarity(
    tender_a: Dict[str, Any],
    tender_b: Dict[str, Any],
    embedding_a: np.ndarray,
    embedding_b: np.ndarray,
    weights: Dict[str, float] = None
) -> float:
    """
    Calculate comprehensive similarity between two tenders.

    Combines multiple similarity metrics:
    - Semantic similarity (embeddings)
    - Keyword overlap (title and description)
    - Department match
    - CPV code overlap
    - Value similarity

    Args:
        tender_a: First tender data
        tender_b: Second tender data
        embedding_a: Embedding for first tender
        embedding_b: Embedding for second tender
        weights: Custom weights for each component (optional)

    Returns:
        Combined similarity score (0.0 to 1.0)
    """
    if weights is None:
        weights = {
            'semantic': 0.5,
            'keyword': 0.2,
            'department': 0.1,
            'cpv': 0.1,
            'value': 0.1
        }

    scores = {}

    # 1. Semantic similarity (from embeddings)
    scores['semantic'] = calculate_cosine_similarity(embedding_a, embedding_b)

    # 2. Keyword overlap
    title_a = tender_a.get('title', '')
    title_b = tender_b.get('title', '')
    desc_a = tender_a.get('description', '')
    desc_b = tender_b.get('description', '')

    title_overlap = keyword_overlap_score(title_a, title_b)
    desc_overlap = keyword_overlap_score(desc_a, desc_b)
    scores['keyword'] = (title_overlap * 0.6 + desc_overlap * 0.4)

    # 3. Department match (same department = 0, different = 1 for diversity)
    dept_a = tender_a.get('buyer_organization', '')
    dept_b = tender_b.get('buyer_organization', '')
    # Different departments is actually an indicator of potential duplication
    # across government, so we score it positively
    scores['department'] = 0.0 if dept_a == dept_b else 1.0

    # 4. CPV code overlap
    cpv_a = set(tender_a.get('cpv_codes', []))
    cpv_b = set(tender_b.get('cpv_codes', []))
    scores['cpv'] = jaccard_similarity(cpv_a, cpv_b)

    # 5. Value similarity (within same order of magnitude)
    value_a = tender_a.get('value_high') or tender_a.get('value_low') or 0
    value_b = tender_b.get('value_high') or tender_b.get('value_low') or 0

    if value_a > 0 and value_b > 0:
        # Calculate ratio (always >= 1)
        ratio = max(value_a, value_b) / min(value_a, value_b)
        # Convert to similarity score (1 = identical, 0 = very different)
        # Values within 2x are considered similar
        if ratio <= 2:
            scores['value'] = 1.0
        elif ratio <= 10:
            scores['value'] = 0.5
        else:
            scores['value'] = 0.0
    else:
        scores['value'] = 0.5  # Neutral if no value data

    # Calculate weighted average
    total_score = sum(scores[key] * weights[key] for key in scores)

    logger.debug(f"Similarity scores: {scores}, Total: {total_score:.3f}")

    return total_score


def find_similar_pairs(
    tenders: List[Dict[str, Any]],
    embeddings: np.ndarray,
    threshold: float = 0.70
) -> List[Tuple[int, int, float]]:
    """
    Find all pairs of similar tenders above a threshold.

    Args:
        tenders: List of tender dictionaries
        embeddings: Matrix of tender embeddings
        threshold: Minimum similarity threshold

    Returns:
        List of tuples (index_a, index_b, similarity_score)
    """
    similar_pairs = []

    n = len(tenders)
    logger.info(f"Finding similar pairs among {n} tenders with threshold {threshold}")

    # Calculate pairwise similarities
    similarity_matrix = calculate_pairwise_similarities(embeddings)

    # Find pairs above threshold
    for i in range(n):
        for j in range(i + 1, n):
            # Calculate comprehensive similarity
            similarity = calculate_tender_similarity(
                tenders[i],
                tenders[j],
                embeddings[i],
                embeddings[j]
            )

            if similarity >= threshold:
                similar_pairs.append((i, j, similarity))

    # Sort by similarity (highest first)
    similar_pairs.sort(key=lambda x: x[2], reverse=True)

    logger.info(f"Found {len(similar_pairs)} similar pairs")

    return similar_pairs


def cluster_similar_tenders(
    tenders: List[Dict[str, Any]],
    embeddings: np.ndarray,
    threshold: float = 0.70
) -> List[List[int]]:
    """
    Group tenders into clusters of similar procurements.

    Uses a simple greedy clustering approach based on similarity threshold.

    Args:
        tenders: List of tender dictionaries
        embeddings: Matrix of tender embeddings
        threshold: Similarity threshold for clustering

    Returns:
        List of clusters, where each cluster is a list of tender indices
    """
    n = len(tenders)
    clusters = []
    assigned = set()

    # Calculate similarity matrix
    similarity_matrix = calculate_pairwise_similarities(embeddings)

    # Greedy clustering
    for i in range(n):
        if i in assigned:
            continue

        # Start a new cluster
        cluster = [i]
        assigned.add(i)

        # Find similar tenders
        for j in range(i + 1, n):
            if j in assigned:
                continue

            # Check similarity with cluster members
            max_similarity = max(
                calculate_tender_similarity(
                    tenders[j],
                    tenders[member],
                    embeddings[j],
                    embeddings[member]
                )
                for member in cluster
            )

            if max_similarity >= threshold:
                cluster.append(j)
                assigned.add(j)

        if len(cluster) > 1:
            clusters.append(cluster)

    logger.info(f"Formed {len(clusters)} clusters from {n} tenders")

    return clusters
