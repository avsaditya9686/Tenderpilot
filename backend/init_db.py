
from backend.database import engine
from backend.models import Base


def initialize_database():
    print("Creating TenderPilot database tables...")

    Base.metadata.create_all(bind=engine)

    print("Database tables created successfully!")


if __name__ == "__main__":
    initialize_database()
