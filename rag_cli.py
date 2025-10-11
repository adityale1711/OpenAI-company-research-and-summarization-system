import os
import sys
import argparse
from src.company_research_and_summarization_system import logger
from src.company_research_and_summarization_system.config.configuration import ConfigurationManager
from src.company_research_and_summarization_system.services.embedding_service import EmbeddingService


def setup_argument_parser() -> argparse.ArgumentParser:
    """Set up the argument parser for the CLI."""
    parser = argparse.ArgumentParser(
        description="RAG Management CLI for OpenAI Company Research Sytem",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
        Examples:
          %(prog)s setup                          # Initialize RAG system
          %(prog)s index                          # Index documents from default knowledge base
          %(prog)s index --source ./my_docs       # Index from specific directory
          %(prog)s index --rebuild                # Rebuild entire index
          %(prog)s status                         # Show system status
          %(prog)s validate                       # Validate system integrity
        """
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Setup command
    subparsers.add_parser("setup", help="Initialize the RAG system")

    # Index command
    index_parser = subparsers.add_parser("index", help="Index documents into the RAG system")
    index_parser.add_argument("--source", help="Source directory for documents")
    index_parser.add_argument("--rebuild", action="store_true", help="Rebuild the entire index")

    # Status command
    subparsers.add_parser("status", help="Show the status of the RAG system")

    # Validate command
    subparsers.add_parser("validate", help="Validate the integrity of the RAG system")

    # Test analysis command
    subparsers.add_parser("test-analysis", help="Test the analysis workflow integration")

    return parser


def setup_rag_system():
    """Initialize and validate RAG system setup."""
    print("Setting up the RAG system...")

    try:
        # Load configuration
        config_manager = ConfigurationManager()
        rag_config = config_manager.get_rag_service_config()

        print("Configuration loaded successfully")
        print(f"Vector DB Type: {rag_config.VECTOR_DB_TYPE}")
        print(f"Embedding Model: {rag_config.EMBEDDING_MODEL}")
        print(f"Knowledge Base Path: {rag_config.KNOWLEDGE_BASE_PATH}")
        print(f"RAG Enabled: {rag_config.ENABLE_RAG}")

        # Create directories
        os.makedirs(rag_config.VECTOR_DB_PATH, exist_ok=True)
        os.makedirs(rag_config.KNOWLEDGE_BASE_PATH, exist_ok=True)
        print("Directories created/verified")

        # Test embedding service
        embedding_service = EmbeddingService(config=rag_config)
        if embedding_service.test_embedding_service():
            print("Embedding service validated successfully")
        else:
            print("Embedding service validation failed")
            return False

        return True
    except Exception as e:
        print(f"Validation failed: {str(e)}")
        logger.error(f"System validation error: {str(e)}")
        return False


def main():
    print("RAG Management CLI")

    parser = setup_argument_parser()
    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return 1

    print(f"Command: {args.command}")

    success = False
    if args.command == "setup":
        success = setup_rag_system()

    if success:
        print("Command completed successfully")
        return 0
    else:
        print("Command failed")
        return 1


if __name__ == '__main__':
    sys.exit(main())
