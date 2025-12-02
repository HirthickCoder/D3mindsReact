import os
from pathlib import Path
from sqlalchemy import create_engine, event
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import Pool
from dotenv import load_dotenv

# Load environment variables from .env file (for local development)
load_dotenv()

def _resolve_database_url() -> tuple[str, dict]:
    """
    Return the database URL and any engine kwargs.
    Priority:
    1. DATABASE_URL from environment (Azure/Production)
    2. Fallback to SQLite for local testing
    """
    url = os.getenv("DATABASE_URL")
    
    if url:
        print(f"✅ Using DATABASE_URL from environment")
        
        # Fix postgres:// to postgresql:// (some services use old format)
        if url.startswith("postgres://"):
            url = url.replace("postgres://", "postgresql://", 1)
            print("   Fixed postgres:// to postgresql://")
        
        # Azure PostgreSQL optimized settings
        engine_kwargs = {
            "pool_pre_ping": True,       # Test connections before using
            "pool_recycle": 3600,        # Recycle connections after 1 hour
            "pool_size": 5,              # Number of permanent connections
            "max_overflow": 10,          # Max temporary connections
            "echo": False,               # Set to True for SQL debugging
            "connect_args": {
                "connect_timeout": 10,
                "options": "-c timezone=utc"
            }
        }
        return url, engine_kwargs
    
    # Fallback to SQLite for local development
    print("⚠️  No DATABASE_URL found, using SQLite for local development")
    db_path = Path(__file__).resolve().parent / "app.db"
    sqlite_url = f"sqlite:///{db_path}"
    sqlite_kwargs = {
        "connect_args": {"check_same_thread": False},
        "echo": False
    }
    return sqlite_url, sqlite_kwargs


# Get database URL and configuration
SQLALCHEMY_DATABASE_URL, ENGINE_KWARGS = _resolve_database_url()

# Create engine
engine = create_engine(SQLALCHEMY_DATABASE_URL, **ENGINE_KWARGS)

# Add connection pool logging for PostgreSQL
@event.listens_for(Pool, "connect")
def receive_connect(dbapi_conn, connection_record):
    print("🔌 New database connection established")

@event.listens_for(Pool, "checkout")
def receive_checkout(dbapi_conn, connection_record, connection_proxy):
    print("📤 Connection checked out from pool")

# Create session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base class for models
Base = declarative_base()

# Test database connection
def test_connection():
    """Test if database connection is working"""
    try:
        with engine.connect() as conn:
            result = conn.execute("SELECT 1")
            result.fetchone()
        print("✅ Database connection successful!")
        print(f"   Database type: {engine.dialect.name}")
        return True
    except Exception as e:
        print(f"❌ Database connection failed: {e}")
        return False

# Initialize connection test
if __name__ != "__main__":
    test_connection()