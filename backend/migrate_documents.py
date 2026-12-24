
from sqlalchemy import inspect, text

from backend.database import engine


def migrate_documents():

    print("Checking documents table...")

    inspector = inspect(engine)

    existing_columns = {
        column["name"]
        for column in inspector.get_columns("documents")
    }

    new_columns = {
        "extracted_text": "TEXT",
        "page_count": "INTEGER",
        "processing_status": "VARCHAR(50) NOT NULL DEFAULT 'pending'",
    }

    with engine.begin() as connection:

        for column_name, column_type in new_columns.items():

            if column_name not in existing_columns:

                print(f"Adding column: {column_name}")

                connection.execute(
                    text(
                        f"ALTER TABLE documents "
                        f"ADD COLUMN {column_name} {column_type}"
                    )
                )

            else:
                print(f"Column already exists: {column_name}")

    print("\nDocument table migration completed!")

    updated_columns = inspect(engine).get_columns("documents")

    print("\nUpdated documents table columns:")

    for column in updated_columns:
        print("-", column["name"])


if __name__ == "__main__":
    migrate_documents()
