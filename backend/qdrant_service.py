import uuid

from qdrant_client import QdrantClient, models
from backend.embedding_service import generate_embedding


QDRANT_URL = "http://localhost:6333"
COLLECTION_NAME = "tenderpilot_documents"
VECTOR_SIZE = 384

client = QdrantClient(url=QDRANT_URL)


def initialize_qdrant():
    """Create the collection if it does not already exist."""

    if not client.collection_exists(COLLECTION_NAME):
        client.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=models.VectorParams(
                size=VECTOR_SIZE,
                distance=models.Distance.COSINE
            )
        )
        print("Qdrant collection created successfully.")
    else:
        print("Qdrant collection already exists.")

    return True


def store_document_chunks(
    tender_id,
    document_id,
    chunks,
    source=None
):
    """Generate embeddings and store document chunks."""

    points = []

    for index, chunk in enumerate(chunks):
        embedding = generate_embedding(chunk)

        if len(embedding) != VECTOR_SIZE:
            raise ValueError(
                f"Expected {VECTOR_SIZE} dimensions, "
                f"received {len(embedding)}"
            )

        points.append(
            models.PointStruct(
                id=str(uuid.uuid4()),
                vector=embedding,
                payload={
                    "tender_id": str(tender_id),
                    "document_id": str(document_id),
                    "chunk_index": index,
                    "text": chunk,
                    "source": source
                }
            )
        )

    if points:
        client.upsert(
            collection_name=COLLECTION_NAME,
            points=points
        )

    print(f"Successfully stored {len(points)} document chunks.")

    return len(points)


def search_documents(query, limit=5, tender_id=None):
    """Search document chunks using semantic similarity."""

    query_vector = generate_embedding(query)

    query_filter = None

    if tender_id is not None:
        query_filter = models.Filter(
            must=[
                models.FieldCondition(
                    key="tender_id",
                    match=models.MatchValue(value=str(tender_id))
                )
            ]
        )

    results = client.query_points(
        collection_name=COLLECTION_NAME,
        query=query_vector,
        query_filter=query_filter,
        limit=limit,
        with_payload=True
    )

    return [
        {
            "score": point.score,
            "text": point.payload.get("text"),
            "tender_id": point.payload.get("tender_id"),
            "document_id": point.payload.get("document_id"),
            "source": point.payload.get("source")
        }
        for point in results.points
    ]


if __name__ == "__main__":
    initialize_qdrant()
