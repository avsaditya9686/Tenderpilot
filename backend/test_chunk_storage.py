
from backend.chunk_storage import store_document_chunks


def main():

    print("Creating chunks from stored TED document...")

    result = store_document_chunks(
        document_id=1,
        chunk_size=1000,
        overlap=150,
    )

    print("\nChunk storage result:")

    for key, value in result.items():
        print(f"{key}: {value}")


if __name__ == "__main__":
    main()
