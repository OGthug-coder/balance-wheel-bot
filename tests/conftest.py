import os
import pytest

# Use in-memory DB for tests
os.environ["BOT_TOKEN"] = "test:token"
os.environ["DATABASE_PATH"] = ":memory:"


@pytest.fixture(autouse=True)
async def reset_db():
    """Reset DB connection before each test to get a fresh in-memory DB."""
    from bot.database import connection
    await connection.close_db()
    connection._db = None
    object.__setattr__(connection.config, "database_path", ":memory:")
    yield
    await connection.close_db()
