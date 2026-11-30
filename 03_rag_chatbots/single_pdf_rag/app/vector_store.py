import shutil
from pathlib import Path

from collections import Counter

from langchain_chroma import Chroma
from langchain_core.documents import Document

from app.chunker import build_legal_chunks
from app.embeddings import get_embedding_model
from app.schemas import LegalChunk


CHROMA_DIRECTORY = Path("chroma_db")
COLLECTION_NAME = "peca_2016"
INDEX_BATCH_SIZE = 20


def convert_chunks_to_documents(
    chunks: list[LegalChunk],
) -> list[Document]:
    """
    Convert validated LegalChunk objects into LangChain
    Document objects accepted by Chroma.
    """

    documents: list[Document] = []

    for chunk in chunks:
        document = Document(
            page_content=chunk.text,
            metadata={
                "chunk_id": chunk.chunk_id,
                "section_number": chunk.section_number,
                "section_title": chunk.section_title,
                "source": chunk.source,
                "part_number": chunk.part_number,
                "character_count": chunk.character_count,
            },
        )

        documents.append(document)

    return documents


def create_vector_store(
    reset_database: bool = False,
) -> Chroma:
    """
    Create or open the persistent PECA Chroma database.

    Args:
        reset_database:
            When True, delete the previous local database
            and rebuild it from the PDF.
    """

    if reset_database and CHROMA_DIRECTORY.exists():
        shutil.rmtree(CHROMA_DIRECTORY)

    embedding_model = get_embedding_model()

    vector_store = Chroma(
        collection_name=COLLECTION_NAME,
        embedding_function=embedding_model,
        persist_directory=str(CHROMA_DIRECTORY),
        collection_metadata={
            "hnsw:space": "cosine",
        },
    )

    return vector_store


def index_legal_chunks() -> Chroma:
    """
    Process the PDF, generate embeddings and store all
    legal chunks in Chroma.
    """

    print("Building validated legal chunks...")

    chunks = build_legal_chunks()

    print(f"Chunks ready for indexing: {len(chunks)}")

    documents = convert_chunks_to_documents(
        chunks
    )

    document_ids = [
        chunk.chunk_id
        for chunk in chunks
    ]
    
    id_counts = Counter(document_ids)

    duplicate_ids = [
        document_id
        for document_id, count in id_counts.items()
        if count > 1
    ]

    if duplicate_ids:
        raise ValueError(
            f"Duplicate Chroma IDs detected: {duplicate_ids}"
        )

    # Rebuild the collection to avoid duplicate records
    # when this indexing script is run again.
    vector_store = create_vector_store(
        reset_database=True
    )

    for start_index in range(
        0,
        len(documents),
        INDEX_BATCH_SIZE,
    ):
        end_index = start_index + INDEX_BATCH_SIZE

        document_batch = documents[
            start_index:end_index
        ]

        id_batch = document_ids[
            start_index:end_index
        ]

        vector_store.add_documents(
            documents=document_batch,
            ids=id_batch,
        )

        print(
            f"Indexed chunks "
            f"{start_index + 1}-"
            f"{min(end_index, len(documents))}"
        )

    print(
        f"\nVector database created at: "
        f"{CHROMA_DIRECTORY.resolve()}"
    )

    return vector_store


def test_retrieval(
    vector_store: Chroma,
) -> None:
    """
    Retrieve the top three chunks for a sample question.
    """

    query = "What is cyber stalking under PECA?"

    results = (
        vector_store
        .similarity_search_with_relevance_scores(
            query=query,
            k=3,
        )
    )

    print("\n" + "=" * 70)
    print("TOP-3 RETRIEVAL TEST")
    print("=" * 70)

    print(f"\nQuery: {query}")

    for position, result in enumerate(
        results,
        start=1,
    ):
        document, relevance_score = result

        print("\n" + "-" * 70)
        print(f"Result: {position}")
        print(
            f"Relevance score: "
            f"{relevance_score:.4f}"
        )
        print(
            f"Section: "
            f"{document.metadata['section_number']}"
        )
        print(
            f"Title: "
            f"{document.metadata['section_title']}"
        )
        print(
            f"Chunk ID: "
            f"{document.metadata['chunk_id']}"
        )
        print("\nRetrieved text:")
        print(document.page_content[:800])

def load_vector_store() -> Chroma:
    """
    Open the existing Chroma database without rebuilding it.
    """

    if not CHROMA_DIRECTORY.exists():
        raise FileNotFoundError(
            "Chroma database was not found. "
            "Run `python -m app.vector_store` first."
        )

    return create_vector_store(
        reset_database=False
    )

def main() -> None:
    vector_store = index_legal_chunks()

    test_retrieval(
        vector_store
    )


if __name__ == "__main__":
    main()