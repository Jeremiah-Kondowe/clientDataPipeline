import psycopg2
from psycopg2 import pool
from contextlib import contextmanager
from config import Config

class DatabasePool:
    _pool = None

    @classmethod
    def initialize(cls):
        """Initializes the PostgreSQL connection pool and verifies schema."""
        if cls._pool is None:
            try:
                cls._pool = psycopg2.pool.SimpleConnectionPool(
                    minconn=1,
                    maxconn=10,
                    host=Config.PG_HOST,
                    port=Config.PG_PORT,
                    dbname=Config.PG_DATABASE,
                    user=Config.PG_USER,
                    password=Config.PG_PASSWORD
                )
                cls.bootstrap_schema()
                print("[Database] PostgreSQL connection pool initialized.")
            except Exception as e:
                print(f"[Database Error] Connection pool initialization failed: {e}")
                print(f"Details -> Host: {Config.PG_HOST}, DB: {Config.PG_DATABASE}, User: {Config.PG_USER}")
                raise

    @classmethod
    @contextmanager
    def get_connection(cls):
        """Context manager for acquiring and releasing pool connections."""
        if cls._pool is None:
            cls.initialize()
        conn = cls._pool.getconn()
        try:
            yield conn
        finally:
            cls._pool.putconn(conn)

    @classmethod
    @contextmanager
    def get_cursor(cls, commit=True):
        """Context manager providing an auto-committing / auto-rolling back cursor."""
        with cls.get_connection() as conn:
            cur = conn.cursor()
            try:
                yield cur
                if commit:
                    conn.commit()
            except Exception:
                conn.rollback()
                raise
            finally:
                cur.close()

    @classmethod
    def bootstrap_schema(cls):
        """Executes schema.sql automatically on startup if tables do not exist."""
        if hasattr(Config, "SCHEMA_FILE") and Config.SCHEMA_FILE.exists():
            try:
                with open(Config.SCHEMA_FILE, "r", encoding="utf-8") as f:
                    schema_sql = f.read()
                with cls.get_cursor(commit=True) as cur:
                    cur.execute(schema_sql)
            except Exception as e:
                print(f"[Database Warning] Schema bootstrap notice: {e}")

    @classmethod
    def close_all(cls):
        """Closes all open connections in the pool."""
        if cls._pool:
            cls._pool.closeall()
            cls._pool = None