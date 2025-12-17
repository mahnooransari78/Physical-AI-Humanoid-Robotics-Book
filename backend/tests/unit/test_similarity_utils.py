"""
Unit test for similarity search functionality in backend/tests/unit/test_similarity_utils.py
"""
import pytest
from backend.src.lib.similarity_utils import (
    cosine_similarity,
    euclidean_distance,
    dot_product_similarity,
    normalize_vector
)


class TestSimilarityUtils:
    """Unit tests for similarity utility functions."""

    def test_cosine_similarity_identical_vectors(self):
        """Test cosine similarity returns 1.0 for identical vectors."""
        vec1 = [1.0, 2.0, 3.0]
        vec2 = [1.0, 2.0, 3.0]
        result = cosine_similarity(vec1, vec2)
        assert result == pytest.approx(1.0, abs=1e-9)

    def test_cosine_similarity_orthogonal_vectors(self):
        """Test cosine similarity returns 0.0 for orthogonal vectors."""
        vec1 = [1.0, 0.0, 0.0]
        vec2 = [0.0, 1.0, 0.0]
        result = cosine_similarity(vec1, vec2)
        assert result == pytest.approx(0.0, abs=1e-9)

    def test_cosine_similarity_opposite_vectors(self):
        """Test cosine similarity returns 0.0 for opposite vectors (converted from -1 to 0)."""
        vec1 = [1.0, 0.0, 0.0]
        vec2 = [-1.0, 0.0, 0.0]
        result = cosine_similarity(vec1, vec2)
        # Cosine similarity of opposite vectors is -1, but our function normalizes to [0,1] range
        # So -1 becomes 0 after normalization: (-(-1) + 1) / 2 = 0
        assert result == pytest.approx(0.0, abs=1e-9)

    def test_cosine_similarity_different_lengths(self):
        """Test cosine similarity raises error for vectors of different lengths."""
        vec1 = [1.0, 2.0]
        vec2 = [1.0, 2.0, 3.0]
        with pytest.raises(ValueError, match="Vectors must have the same length"):
            cosine_similarity(vec1, vec2)

    def test_cosine_similarity_empty_vectors(self):
        """Test cosine similarity raises error for empty vectors."""
        vec1 = []
        vec2 = []
        with pytest.raises(ValueError, match="Vectors cannot be empty"):
            cosine_similarity(vec1, vec2)

    def test_cosine_similarity_range(self):
        """Test cosine similarity always returns value in [0, 1] range."""
        vec1 = [0.5, 0.5, 0.5]
        vec2 = [-0.5, -0.5, -0.5]
        result = cosine_similarity(vec1, vec2)
        assert 0.0 <= result <= 1.0

    def test_euclidean_distance_same_point(self):
        """Test euclidean distance returns 0.0 for identical points."""
        vec1 = [1.0, 2.0, 3.0]
        vec2 = [1.0, 2.0, 3.0]
        result = euclidean_distance(vec1, vec2)
        assert result == pytest.approx(0.0, abs=1e-9)

    def test_euclidean_distance_different_points(self):
        """Test euclidean distance calculation."""
        vec1 = [0.0, 0.0]
        vec2 = [3.0, 4.0]
        result = euclidean_distance(vec1, vec2)
        # Distance = sqrt((3-0)^2 + (4-0)^2) = sqrt(9 + 16) = sqrt(25) = 5
        assert result == pytest.approx(5.0, abs=1e-9)

    def test_euclidean_distance_different_lengths(self):
        """Test euclidean distance raises error for vectors of different lengths."""
        vec1 = [1.0, 2.0]
        vec2 = [1.0, 2.0, 3.0]
        with pytest.raises(ValueError, match="Vectors must have the same length"):
            euclidean_distance(vec1, vec2)

    def test_euclidean_distance_empty_vectors(self):
        """Test euclidean distance raises error for empty vectors."""
        vec1 = []
        vec2 = []
        with pytest.raises(ValueError, match="Vectors cannot be empty"):
            euclidean_distance(vec1, vec2)

    def test_dot_product_similarity_identical_normalized_vectors(self):
        """Test dot product similarity returns 1.0 for identical normalized vectors."""
        vec1 = [1.0, 0.0]
        vec2 = [1.0, 0.0]
        result = dot_product_similarity(vec1, vec2)
        assert result == pytest.approx(1.0, abs=1e-9)

    def test_dot_product_similarity_orthogonal_vectors(self):
        """Test dot product similarity returns 0.5 for orthogonal vectors."""
        vec1 = [1.0, 0.0]
        vec2 = [0.0, 1.0]
        result = dot_product_similarity(vec1, vec2)
        assert result == pytest.approx(0.5, abs=1e-9)  # (0 + 1) / 2 = 0.5

    def test_dot_product_similarity_opposite_vectors(self):
        """Test dot product similarity returns 0.0 for opposite vectors."""
        vec1 = [1.0, 0.0]
        vec2 = [-1.0, 0.0]
        result = dot_product_similarity(vec1, vec2)
        assert result == pytest.approx(0.0, abs=1e-9)

    def test_dot_product_similarity_different_lengths(self):
        """Test dot product similarity raises error for vectors of different lengths."""
        vec1 = [1.0, 2.0]
        vec2 = [1.0, 2.0, 3.0]
        with pytest.raises(ValueError, match="Vectors must have the same length"):
            dot_product_similarity(vec1, vec2)

    def test_dot_product_similarity_empty_vectors(self):
        """Test dot product similarity raises error for empty vectors."""
        vec1 = []
        vec2 = []
        with pytest.raises(ValueError, match="Vectors cannot be empty"):
            dot_product_similarity(vec1, vec2)

    def test_normalize_vector_unit_vector(self):
        """Test normalize_vector returns unit vector."""
        vec = [3.0, 4.0]
        result = normalize_vector(vec)
        # Length of [3, 4] is 5, so normalized is [3/5, 4/5] = [0.6, 0.8]
        expected_magnitude = (result[0]**2 + result[1]**2)**0.5
        assert expected_magnitude == pytest.approx(1.0, abs=1e-9)

    def test_normalize_vector_zero_vector(self):
        """Test normalize_vector returns zero vector for zero input."""
        vec = [0.0, 0.0]
        result = normalize_vector(vec)
        assert result == [0.0, 0.0]

    def test_normalize_vector_single_element(self):
        """Test normalize_vector works with single element vector."""
        vec = [5.0]
        result = normalize_vector(vec)
        # Normalized single element [5] should be [1] since magnitude is 5
        assert result[0] == pytest.approx(1.0, abs=1e-9)

    def test_normalize_vector_empty_vector(self):
        """Test normalize_vector raises error for empty vector."""
        vec = []
        with pytest.raises(ValueError, match="Vector cannot be empty"):
            normalize_vector(vec)