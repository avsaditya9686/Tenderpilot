from backend.qdrant_service import (
    initialize_qdrant,
    store_document_chunks,
    search_documents
)


def main():
    print("\n--- TENDERPILOT QDRANT TEST ---")

    # 1. Initialize collection
    initialize_qdrant()

    # 2. Sample German procurement document
    german_chunks = [
        """
        Der Auftragnehmer muss mindestens drei Jahre
        Erfahrung mit Cloud-Infrastrukturen besitzen.
        Kenntnisse in AWS und Microsoft Azure sind erforderlich.
        """,

        """
        Das Unternehmen muss ein gültiges
        Informationssicherheitszertifikat vorlegen.
        ISO 27001 wird bevorzugt.
        """,

        """
        Das Angebot muss spätestens am 30. Januar 2027
        elektronisch eingereicht werden.
        Verspätete Angebote werden nicht berücksichtigt.
        """
    ]

    # 3. Store document chunks
    count = store_document_chunks(
        tender_id="TEST-TENDER-001",
        document_id="TEST-DOC-001",
        chunks=german_chunks,
        source="sample_german_tender.txt"
    )

    print(f"\nStored chunks: {count}")

    # 4. Search using an English question
    query = "What cloud infrastructure experience is required?"

    print(f"\nEnglish search query: {query}")

    results = search_documents(query, limit=3)

    # 5. Display results
    print("\n--- SEARCH RESULTS ---")

    for i, result in enumerate(results, start=1):
        print(f"\nResult {i}")
        print("Similarity score:", round(result["score"], 4))
        print("Tender ID:", result["tender_id"])
        print("Document text:", result["text"])

    if results:
        print("\nSUCCESS: Semantic search returned results!")
    else:
        print("\nNo results found.")


if __name__ == "__main__":
    main()
