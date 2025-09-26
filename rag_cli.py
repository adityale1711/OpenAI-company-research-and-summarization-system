import sys
import argparse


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


def main():
    print("RAG Management CLI")

    parser = setup_argument_parser()
    args = parser.parse_args()

    if not args.command:
        parser.print_help()


if __name__ == '__main__':
    sys.exit(main())
