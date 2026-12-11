import os

from dotenv import load_dotenv
from psycopg_pool import AsyncConnectionPool

load_dotenv()

DATABASE_URL = os.environ["DATABASE_URL"]

db_pool = AsyncConnectionPool(
    conninfo=DATABASE_URL,
    min_size=2,
    max_size=10,
    timeout=10,
    open=False
)


async def open_database_pool() -> None:
    await db_pool.open()
    await db_pool.wait()


async def close_database_pool() -> None:
    await db_pool.close()