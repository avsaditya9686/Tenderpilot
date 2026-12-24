
from sentence_transformers import SentenceTransformer


MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

# Use CPU to avoid the current Apple Metal compatibility issue.
DEVICE = "cpu"

_model = None


def get_embedding_model():
    """
    Load the embedding model once and reuse it.
    """

    global _model

    if _model is None:
        print(f"Loading embedding model: {MODEL_NAME}")
        print(f"Using device: {DEVICE}")

        _model = SentenceTransformer(
            MODEL_NAME,
            device=DEVICE,
        )

        print("Embedding model loaded successfully.")

    return _model


def generate_embedding(text: str) -> list[float]:
    """
    Generate a 384-dimensional embedding for one text.
    """

    if not text or not text.strip():
        raise ValueError("Text cannot be empty.")

    model = get_embedding_model()

    embedding = model.encode(
        text,
        normalize_embeddings=True,
        device=DEVICE,
    )

    return embedding.tolist()


def generate_embeddings(texts: list[str]) -> list[list[float]]:
    """
    Generate embeddings for multiple text chunks.
    """

    if not texts:
        return []

    if any(not text or not text.strip() for text in texts):
        raise ValueError("All input texts must be non-empty.")

    model = get_embedding_model()

    embeddings = model.encode(
        texts,
        normalize_embeddings=True,
        batch_size=16,
        show_progress_bar=True,
        device=DEVICE,
    )

    return embeddings.tolist()
