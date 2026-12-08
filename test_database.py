
from jobpilot.database.connection import (
    DATABASE_PATH,
    test_connection as check_database_connection,
)


def test_database_connection():
    assert check_database_connection() is True


def test_database_path_is_configured():
    assert DATABASE_PATH is not None
