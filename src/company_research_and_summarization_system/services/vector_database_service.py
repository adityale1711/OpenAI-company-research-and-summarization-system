import os
from abc import ABC, abstractmethod
from typing import List, Dict
from src.company_research_and_summarization_system import logger
from src.company_research_and_summarization_system.entity.config_entity import RAGServiceConfig

try:
    import chromadb
    from chromadb.config import Settings
    CHROMA_AVAILABLE = True
except ImportError:
    CHROMA_AVAILABLE = False
    logger.warning("ChromaDB not available. Install with: pip install chromadb")


class VectorDatabaseInterface(ABC):
    """Abstract interface for vector database operations."""

    def add_document(self, document: List[str], embeddings: List[List[float]], metadata: List[Dict] = None,
                     ids: List[str] = None):
        """Add documents and their embeddings to the vector database."""
        pass

    def search(self, query_embedding: List[float], top_k: int = 5, similarity_threshold: float = 0.7) -> List[Dict]:
        """Search for similar documents based on the query embedding."""
        pass

    def delete(self, ids: List[str]):
        """Delete documents from the vector database by their IDs."""
        pass

    def get_collection_info(self) -> Dict:
        """Get information about the vector collection."""
        pass


class ChromaVectorDatabase(VectorDatabaseInterface):
    """ChromaDB implementation of vector database operations."""

    def __init__(self, config: RAGServiceConfig):
        """
        Initialize ChromaDB vector database.

        Args:
            config (RAGServiceConfig): RAG configuration containing database settings
        """

        if not CHROMA_AVAILABLE:
            raise ImportError("ChromaDB is not available. Install with: pip install chromadb")

        self.config = config
        self.db_path = config.VECTOR_DB_PATH
        self.collection_name = config.COLLECTION_NAME

        # Ensure database directory exists
        os.makedirs(self.db_path, exist_ok=True)

        # Initialize ChromaDB client
        self.client = chromadb.PersistentClient(
            path=self.db_path,
            settings=Settings(
                anonymized_telemetry=False,
                allow_reset=True,
            )
        )

        # Create or get the collection
        try:
            self.collection = self.client.get_collection(self.collection_name)
            logger.info(f"Loaded existing ChromaDB collection: {self.collection_name}")
        except:
            self.collection = self.client.create_collection(self.collection_name,
                                                            metadata={"description": "Company Research Knowledge Base"})
            logger.info(f"Created new ChromaDB collection: {self.collection_name}")

    def add_documents(self, documents: List[str], embeddings: List[List[float]], metadata: List[Dict] = None,
                      ids: List[str] = None):
        """
        Add documents with their embeddings to ChromaDB.

        Args:
            documents (List[str]): List of document texts
            embeddings (List[List[float]]): List of document embeddings
            metadata (List[Dict], optional): List of metadata dictionaries
            ids (List[str], optional): List of document IDs
        """
        try:
            # Generate IDs if not provided
            if ids is None:
                ids = [f"doc_{i}_{hash(doc)}" for i, doc in enumerate(documents)]

            # Prepare metadata if not provided
            if metadata is None:
                metadata = [{"text": doc[:100] + "..."} for doc in documents]

            # Add documents to collection
            self.collection.add(
                documents=documents,
                embeddings=embeddings,
                metadatas=metadata,
                ids=ids
            )
            logger.info(f"Added {len(documents)} documents to ChromaDB collection")
        except Exception as e:
            logger.error(f"Error adding documents to ChromaDB: {str(e)}")
            raise

    def search(self, query_embedding: List[float], top_k: int = 5, similarity_threshold: float = 0.7) -> List[Dict]:
        """
        Search for similar documents in ChromaDB.

        Args:
            query_embedding (List[float]): Query embedding vector
            top_k (int): Number of top results to return
            similarity_threshold (float): Minimum similarity score threshold

        Returns:
            List[Dict]: List of similar documents with metadata
        """
        try:
            # Perform similarity search
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=top_k
            )

            # Format results
            formatted_results = []
            if results['documents'] and results['documents'][0]:
                for i, (doc, metadata, distance) in enumerate(zip(results['documents'][0], results['metadatas'][0],
                                                                  results['distances'][0])):
                    # Convert distance to similarity score (ChromaDB uses distance)
                    similarity = 1 - distance

                    if similarity >= similarity_threshold:
                        formatted_results.append({
                            "document": doc,
                            "metadata": metadata,
                            "similarity": similarity,
                            "rank": i + 1
                        })

            logger.info(f"ChromaDB search returned {len(formatted_results)} results above threshold")
            return formatted_results
        except Exception as e:
            logger.error(f"Error during ChromaDB search: {str(e)}")
            return []

    def delete(self, ids: List[str]):
        """
        Delete documents from ChromaDB by their IDs.

        Args:
            ids (List[str]): List of document IDs to delete
        """
        try:
            self.collection.delete(ids=ids)
            logger.info(f"Deleted {len(ids)} documents from ChromaDB collection")
        except Exception as e:
            logger.error(f"Error deleting documents from ChromaDB: {str(e)}")
            raise

    def get_collection_info(self) -> Dict:
        """
        Get information about the ChromaDB collection.

        Returns:
            Dict: Collection information including name and number of documents
        """
        try:
            count = self.collection.count()
            return {
                'name': self.collection_name,
                'count': count,
                'type': 'ChromaDB'
            }
        except Exception as e:
            logger.error(f"Error retrieving ChromaDB collection info: {str(e)}")
            return {'name': self.collection_name, 'count': 0, 'type': 'ChromaDB'}


class VectorDatabaseService:
    """
    Unified vector database service that provides a consistent interface
    for different vector database implementations (ChromaDB, FAISS).
    """

    def __init__(self, config: RAGServiceConfig):
        """
        Initialize the vector database service.

        Args:
            config (RAGServiceConfig): RAG configuration containing database settings
        """
        self.config = config
        self.db_type = config.VECTOR_DB_TYPE.lower()

        # Initialize the appropriate database implementation
        if self.db_type == 'chroma':
            self.db = ChromaVectorDatabase(config)

        logger.info(f"Initialized {self.db_type.upper()} vector database service")

    def add_documents(self, documents: List[str], embeddings: List[List[float]], metadata: List[Dict] = None,
                      ids: List[str] = None):
        """Add documents to the vector database."""
        return self.db.add_documents(documents, embeddings, metadata, ids)

    def search(self, query_embedding: List[float], top_k: int = None, similarity_threshold: float = None) -> List[Dict]:
        """Search for similar documents in the vector database."""
        top_k = top_k or self.config.RETRIEVAL_TOP_K
        similarity_threshold = similarity_threshold or self.config.SIMILARITY_THRESHOLD
        return self.db.search(query_embedding, top_k, similarity_threshold)

    def delete(self, ids: List[str]):
        """Delete documents from the vector database by their IDs."""
        return self.db.delete(ids)

    def get_collection_info(self) -> Dict:
        """Get information about the vector collection."""
        return self.db.get_collection_info()

    def is_empty(self) -> bool:
        """Check if the vector database collection is empty."""
        info = self.get_collection_info()
        return info.get('count', 0) == 0
