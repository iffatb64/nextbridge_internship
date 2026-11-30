from dotenv import load_dotenv
from langchain_google_genai import (
    GoogleGenerativeAIEmbeddings,
)


# Load environment variables from .env
load_dotenv()


EMBEDDING_MODEL_NAME = "gemini-embedding-001"
EMBEDDING_DIMENSIONS = 768


def get_embedding_model() -> GoogleGenerativeAIEmbeddings:
    """
    Create and return the Gemini embedding model.

    The same model object will later be used by Chroma
    for document and query embeddings.
    """

    return GoogleGenerativeAIEmbeddings(
        model=EMBEDDING_MODEL_NAME,
        output_dimensionality=EMBEDDING_DIMENSIONS,
    )


def main() -> None:
    """
    Run a small test to confirm that the Gemini API key
    and embedding model are working.
    """

    embedding_model = get_embedding_model()

    test_query = (
        "What is cyber stalking under PECA?"
    )

    vector = embedding_model.embed_query(
        test_query
    )

    print("Embedding generated successfully!")
    print(f"Query: {test_query}")
    print(f"Vector dimensions: {len(vector)}")
    print(f"First five values: {vector[:5]}")


if __name__ == "__main__":
    main()