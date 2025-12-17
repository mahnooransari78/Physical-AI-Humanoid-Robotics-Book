class RetrievalError(Exception):
    """Base exception for retrieval-related errors."""
    pass


class QdrantConnectionError(RetrievalError):
    """Exception raised when connection to Qdrant fails."""
    pass


class QdrantCollectionError(RetrievalError):
    """Exception raised when Qdrant collection operations fail."""
    pass


class InvalidQueryError(RetrievalError):
    """Exception raised when query parameters are invalid."""
    pass


class MetadataValidationError(RetrievalError):
    """Exception raised when metadata validation fails."""
    pass


class SimilaritySearchError(RetrievalError):
    """Exception raised when similarity search operations fail."""
    pass


class ConfigurationError(RetrievalError):
    """Exception raised when configuration is invalid."""
    pass