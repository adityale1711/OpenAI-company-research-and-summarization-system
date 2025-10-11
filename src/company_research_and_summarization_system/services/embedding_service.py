import time
import openai
from typing import List
from ratelimit import sleep_and_retry, limits
from src.company_research_and_summarization_system import logger
from src.company_research_and_summarization_system.entity.config_entity import RAGServiceConfig


class EmbeddingService:
    """
    Service for generating text embeddings using OpenAI's embedding models.

    This service provides a comprehensive interface for converting text into
    vector embeddings that can be used for semantic search and similarity
    comparison in RAG systems.

    The service includes intelligent rate limiting, batch processing capabilities,
    and robust error handling to ensure reliable embedding generation at scale.
    """

    def __init__(self, config: RAGServiceConfig):
        """
        Initialize the embedding service with the provided configuration.

        Args:
            config (RAGServiceConfig): RAG configuration containing embedding settings
        """
        self.config = config
        self.model = config.EMBEDDING_MODEL
        self.api_key = config.EMBEDDING_API_KEY

        # Initialize OpenAI client
        self.client = openai.OpenAI(api_key=self.api_key)

        # Rate limiting settings
        self.max_requests_per_minute = 3000
        self.max_tokens_per_minute = 1000000

        logger.info(f"Initialized EmbeddingService with model: {self.model}")

    @sleep_and_retry
    @limits(calls=3000, period=60)
    def _create_embedding(self, text: str) -> List[float]:
        """
        Create an embedding for a single text string.

        Args:
            text (str): Text to embed

        Returns:
            List[float]: Embedding vector

        Raises:
            Exception: If embedding generation fails after retries
        """
        try:
            # Clean and prepare text
            cleaned_text = text.strip().replace("\n", " ")
            if not cleaned_text:
                logger.warning("Empty text provided for embedding")
                return []

            # Create embedding using OpenAI API
            response = self.client.embeddings.create(
                model=self.model,
                input=cleaned_text
            )

            # Extract embedding vector from response
            embedding = response.data[0].embedding

            logger.debug(f"Generated embedding for text of length {len(cleaned_text)}")
            return embedding
        except openai.RateLimitError as e:
            logger.warning(f"Rate limit hit, waiting before retrying: {str(e)}")
            time.sleep(60)
            raise
        except openai.APIError as e:
            logger.error(f"OpenAI API error during embedding: {str(e)}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error during embedding: {str(e)}")
            raise

    def test_embedding_service(self) -> bool:
        """
        Test the embedding service with a simple text.

        Returns:
            bool: True if service is working correctly
        """
        try:
            test_text = "This is a test sentence for embedding service validation."
            embedding = self._create_embedding(test_text)

            if embedding and len(embedding) > 0:
                logger.info("Embedding service test successful")
                return True
            else:
                logger.error("Embedding service test failed: empty embedding returned")
                return False
        except Exception as e:
            logger.error(f"Embedding service test failed: {str(e)}")
            return False
