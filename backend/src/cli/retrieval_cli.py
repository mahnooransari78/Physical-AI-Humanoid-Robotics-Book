#!/usr/bin/env python3
"""
CLI interface for testing similarity search functionality.
"""
import argparse
import json
import sys
from typing import List
import logging

# Setup basic logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')

from ..models.query_request import QueryRequest
from ..services.qdrant_client import QdrantClient
from ..exceptions import RetrievalError, QdrantConnectionError


def create_parser() -> argparse.ArgumentParser:
    """Create argument parser for the CLI."""
    parser = argparse.ArgumentParser(
        description="Qdrant Retrieval CLI - Test vector similarity search functionality"
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Search command
    search_parser = subparsers.add_parser("search", help="Perform similarity search")
    search_parser.add_argument("--query-embedding", type=float, nargs="+",
                              help="Query embedding as space-separated floats")
    search_parser.add_argument("--query-text", type=str,
                              help="Query text (embedding required separately)")
    search_parser.add_argument("--top-k", type=int, default=10,
                              help="Number of results to return (default: 10)")
    search_parser.add_argument("--threshold", type=float, default=0.5,
                              help="Minimum similarity threshold (default: 0.5)")
    search_parser.add_argument("--collection", type=str, default="content_chunks",
                              help="Collection name to search in (default: content_chunks)")

    # Test pipeline command
    test_parser = subparsers.add_parser("test-pipeline", help="Run end-to-end pipeline test")

    # Info command
    info_parser = subparsers.add_parser("info", help="Get collection information")

    # Connect command
    connect_parser = subparsers.add_parser("connect", help="Test connection to Qdrant")

    # Validate metadata command
    validate_parser = subparsers.add_parser("validate-metadata", help="Validate metadata integrity of search results")
    validate_parser.add_argument("--query-embedding", type=float, nargs="+",
                                help="Query embedding as space-separated floats for metadata validation")
    validate_parser.add_argument("--top-k", type=int, default=10,
                                help="Number of results to validate (default: 10)")
    validate_parser.add_argument("--threshold", type=float, default=0.5,
                                help="Minimum similarity threshold (default: 0.5)")

    # Pipeline validation command
    pipeline_parser = subparsers.add_parser("pipeline-validation", help="Validate end-to-end pipeline functionality")
    pipeline_parser.add_argument("--query-embedding", type=float, nargs="+",
                                help="Query embedding as space-separated floats for pipeline validation")
    pipeline_parser.add_argument("--min-results", type=int, default=1,
                                help="Minimum number of results expected (default: 1)")

    return parser


def handle_search(args) -> None:
    """Handle the search command."""
    try:
        # Create query request
        query = QueryRequest(
            query_embedding=args.query_embedding,
            query_text=args.query_text,
            top_k=args.top_k,
            threshold=args.threshold
        )

        # Create Qdrant client
        client = QdrantClient.from_config()

        # Perform search
        results = client.search(query)

        # Print results
        print(f"Found {len(results)} results:")
        for i, result in enumerate(results):
            print(f"\n{i+1}. Similarity: {result.similarity_score:.4f} (Rank: {result.rank})")
            print(f"   Content: {result.content_chunk.content[:100]}...")
            print(f"   URL: {result.content_chunk.url}")
            print(f"   Section: {result.content_chunk.section}")
            print(f"   Chunk ID: {result.content_chunk.chunk_id}")

    except QdrantConnectionError as e:
        print(f"Connection error: {e}", file=sys.stderr)
        sys.exit(1)
    except ValueError as e:
        print(f"Value error: {e}", file=sys.stderr)
        sys.exit(1)
    except RetrievalError as e:
        print(f"Retrieval error: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Unexpected error: {e}", file=sys.stderr)
        sys.exit(1)


def handle_validate_metadata(args) -> None:
    """Handle the validate-metadata command."""
    print("This command would validate metadata from search results.")
    print("In a real implementation, this would:")
    print("1. Perform a search with specific parameters")
    print("2. Validate all metadata fields (URL, section, chunk ID) in the results")
    print("3. Report any validation issues found")

    # Note: For this to work properly, we'd need to perform an actual search
    # and then validate the metadata of the results
    print("\nMetadata validation requires actual search results to validate.")


def handle_test_pipeline(args) -> None:
    """Handle the test-pipeline command."""
    print("Testing end-to-end pipeline...")

    try:
        from ..services.retrieval_service import RetrievalService

        # Create Qdrant client
        client = QdrantClient.from_config()

        # Create retrieval service
        service = RetrievalService(client)

        # Test connection
        print("1. Testing connection...")
        if client.validate_connection():
            print("   ✓ Connection successful")
        else:
            print("   ✗ Connection failed")
            sys.exit(1)

        # Test collection info
        print("2. Getting collection info...")
        info = client.get_collection_info()
        print(f"   Collection exists: {info.get('exists', False)}")
        print(f"   Points count: {info.get('points_count', 0)}")

        # Create a sample query
        sample_embedding = [0.1, 0.2, 0.3, 0.4, 0.5] * 10  # Example embedding
        query = QueryRequest(
            query_embedding=sample_embedding,
            top_k=5,
            threshold=0.3
        )

        # Test search
        print("3. Performing search test...")
        results = client.search(query)
        print(f"   Retrieved {len(results)} results")

        if results:
            print("   ✓ Search successful")
            print(f"   Sample result - Similarity: {results[0].similarity_score:.4f}")
        else:
            print("   ⚠ No results found (this may be normal if collection is empty)")

        # Test metadata validation
        print("4. Testing metadata validation...")
        if results:
            metadata_valid = service.validate_metadata_from_results(results)
            if metadata_valid:
                print("   ✓ Metadata validation passed")
            else:
                print("   ⚠ Some metadata validation issues found")
        else:
            print("   ⚠ Skipping metadata validation (no results to validate)")

        # Test end-to-end pipeline validation
        print("5. Performing comprehensive pipeline validation...")
        validation_results = service.validate_end_to_end_pipeline(
            test_embedding=sample_embedding,
            expected_min_results=0  # Allow 0 results for testing purposes
        )

        overall_success = validation_results.get('overall_success', False)
        if overall_success:
            print("   ✓ End-to-end pipeline validation successful")
        else:
            print("   ⚠ End-to-end pipeline validation issues found")
            errors = validation_results.get('errors', [])
            if errors:
                for error in errors[:2]:  # Show first 2 errors
                    print(f"     - {error}")

        print("\n✓ Comprehensive pipeline test completed")
        print(f"  Overall status: {'SUCCESS' if overall_success else 'ISSUES FOUND'}")

    except Exception as e:
        print(f"Pipeline test failed: {e}", file=sys.stderr)
        sys.exit(1)


def handle_info(args) -> None:
    """Handle the info command."""
    try:
        client = QdrantClient.from_config()
        info = client.get_collection_info()

        print("Collection Information:")
        print(f"  Exists: {info.get('exists', False)}")
        print(f"  Points Count: {info.get('points_count', 0)}")

        if 'config' in info:
            config = info['config']
            print(f"  Vector Size: {config.get('vector_size', 'N/A')}")
            print(f"  Distance: {config.get('distance', 'N/A')}")

        if 'error' in info:
            print(f"  Error: {info['error']}")

    except Exception as e:
        print(f"Error getting collection info: {e}", file=sys.stderr)
        sys.exit(1)


def handle_validate_metadata(args) -> None:
    """Handle the validate-metadata command."""
    try:
        from ..services.retrieval_service import RetrievalService

        # Create Qdrant client
        client = QdrantClient.from_config()

        # Create retrieval service
        service = RetrievalService(client)

        # Check if we have an embedding to use for the search
        if args.query_embedding:
            # Create a query with the provided embedding
            from ..models.query_request import QueryRequest
            query = QueryRequest(
                query_embedding=args.query_embedding,
                top_k=args.top_k,
                threshold=args.threshold
            )

            # Perform search to get results
            results = client.search(query)
        else:
            # If no embedding provided, we'll use a default one for testing
            print("No query embedding provided, using default embedding for validation test...")
            default_embedding = [0.1] * 10  # Default embedding for testing
            query = QueryRequest(
                query_embedding=default_embedding,
                top_k=args.top_k,
                threshold=args.threshold
            )
            results = client.search(query)

        print(f"Validating metadata for {len(results)} results...")

        # Validate metadata
        is_valid = service.validate_metadata_from_results(results)

        if is_valid:
            print("✓ All metadata is valid and complete")
        else:
            print("✗ Some metadata validation failed")

            # Provide more detailed feedback about what might be wrong
            for i, result in enumerate(results):
                chunk = result.content_chunk
                issues = []

                if not chunk.url or not client._is_valid_url(chunk.url):
                    issues.append("Invalid URL")
                if not chunk.section or not chunk.section.strip():
                    issues.append("Missing section")
                if not chunk.chunk_id or not chunk.chunk_id.strip():
                    issues.append("Missing chunk ID")
                if not chunk.id or not chunk.id.strip():
                    issues.append("Missing ID")
                if not chunk.content or not chunk.content.strip():
                    issues.append("Missing content")

                if issues:
                    print(f"  Result {i+1}: {', '.join(issues)}")

        # Print summary
        print(f"\nMetadata validation summary:")
        print(f"  Total results: {len(results)}")
        print(f"  Validation passed: {is_valid}")

    except Exception as e:
        print(f"Metadata validation failed: {e}", file=sys.stderr)
        sys.exit(1)


def handle_pipeline_validation(args) -> None:
    """Handle the pipeline-validation command."""
    try:
        from ..services.retrieval_service import RetrievalService

        # Create Qdrant client
        client = QdrantClient.from_config()

        # Create retrieval service
        service = RetrievalService(client)

        # Use a default embedding for testing if none provided
        if args.query_embedding:
            test_embedding = args.query_embedding
        else:
            print("No query embedding provided, using default embedding for pipeline validation...")
            test_embedding = [0.1, 0.2, 0.3, 0.4, 0.5] * 20  # Default test embedding

        print("Validating end-to-end pipeline...")

        # Perform end-to-end pipeline validation
        validation_results = service.validate_end_to_end_pipeline(
            test_embedding=test_embedding,
            expected_min_results=args.min_results
        )

        # Print validation results
        print(f"\nPipeline Validation Results:")
        print(f"  Connection successful: {validation_results.get('connection_successful', False)}")
        print(f"  Search successful: {validation_results.get('search_successful', False)}")
        print(f"  Metadata validation: {validation_results.get('metadata_valid', False)}")
        print(f"  Minimum results met: {validation_results.get('min_results_met', False)}")
        print(f"  Results count: {validation_results.get('results_count', 0)}")
        print(f"  Overall success: {validation_results.get('overall_success', False)}")

        # Print performance metrics if available
        perf_metrics = validation_results.get('performance_metrics', {})
        if perf_metrics:
            print(f"\nPerformance Metrics:")
            if 'search_time' in perf_metrics:
                print(f"  Search time: {perf_metrics['search_time']:.4f}s")
            if 'connection_time' in perf_metrics:
                print(f"  Connection time: {perf_metrics['connection_time']:.4f}s")
            if 'average_similarity' in perf_metrics:
                print(f"  Average similarity: {perf_metrics['average_similarity']:.4f}")
            if 'top_similarity' in perf_metrics:
                print(f"  Top similarity: {perf_metrics['top_similarity']:.4f}")
            if 'result_diversity' in perf_metrics:
                print(f"  Result diversity (unique URLs): {perf_metrics['result_diversity']}")

        # Print any errors
        errors = validation_results.get('errors', [])
        if errors:
            print(f"\nErrors encountered:")
            for error in errors:
                print(f"  - {error}")

        # Exit with appropriate code
        if not validation_results.get('overall_success', False):
            sys.exit(1)

    except Exception as e:
        print(f"Pipeline validation failed: {e}", file=sys.stderr)
        sys.exit(1)


def handle_connect(args) -> None:
    """Handle the connect command."""
    try:
        client = QdrantClient.from_config()
        is_connected = client.validate_connection()

        if is_connected:
            print("✓ Successfully connected to Qdrant")
        else:
            print("✗ Failed to connect to Qdrant")
            sys.exit(1)

    except Exception as e:
        print(f"Connection test failed: {e}", file=sys.stderr)
        sys.exit(1)


def main():
    """Main CLI entry point."""
    parser = create_parser()
    args = parser.parse_args()

    if args.command == "search":
        handle_search(args)
    elif args.command == "test-pipeline":
        handle_test_pipeline(args)
    elif args.command == "info":
        handle_info(args)
    elif args.command == "connect":
        handle_connect(args)
    elif args.command == "validate-metadata":
        handle_validate_metadata(args)
    elif args.command == "pipeline-validation":
        handle_pipeline_validation(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()