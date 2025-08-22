import psycopg2
from dotenv import load_dotenv
import os
from urllib.parse import urlparse
import logging

# Load environment variables
load_dotenv()

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def get_database_connection():
    """Create and return a database connection"""
    try:
        database_url = os.getenv("DATABASE_URL")
        if not database_url:
            raise ValueError("DATABASE_URL not found in environment variables")
        
        logger.info("Connecting to database...")
        conn = psycopg2.connect(database_url)
        logger.info("Database connection successful!")
        return conn
    
    except psycopg2.Error as e:
        logger.error(f"Database connection error: {e}")
        raise
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        raise

def get_database_config():
    """Parse DATABASE_URL and return connection parameters"""
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        return None
    
    parsed = urlparse(database_url)
    return {
        'host': parsed.hostname,
        'port': parsed.port,
        'database': parsed.path[1:],  # Remove leading slash
        'user': parsed.username,
        'password': parsed.password
    }

# Create connection instance
try:
    conn = get_database_connection()
except Exception as e:
    logger.warning(f"Failed to establish initial connection: {e}")
    conn = None
