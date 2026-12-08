
from jobpilot.database.base import Base
from jobpilot.database.connection import engine

# Import models so SQLAlchemy registers all table definitions.
from jobpilot.database import models  # noqa: F401


def initialize_database() -> None:
    """Create missing database tables."""
    Base.metadata.create_all(bind=engine)
