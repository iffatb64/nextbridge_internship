from functools import lru_cache

from langchain_ollama import OllamaEmbeddings

from app.config import (
    OLLAMA_BASE_URL,
    OLLAMA_EMBEDDING_MODEL,
)


@lru_cache(maxsize=1)
def get_embedding_model() -> OllamaEmbeddings:
    """
    Return the local Ollama embedding model used
    for PDF chunks and user questions.
    """

    return OllamaEmbeddings(
        model=OLLAMA_EMBEDDING_MODEL,
        base_url=OLLAMA_BASE_URL,
    )


def main() -> None:
    """
    Test the local Ollama embedding model.
    """

    embedding_model = get_embedding_model()

    test_query = "This is a test document."

    vector = embedding_model.embed_query(
        test_query
    )

    print("Embedding generated successfully!")
    print(f"Query: {test_query}")
    print(f"Vector dimensions: {len(vector)}")
    print(f"First five values: {vector[:5]}")


if __name__ == "__main__":
    main()