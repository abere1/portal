import psycopg
from config import DATABASE_URL
def get_connection():
    with psycopg.connect(DATABASE_URL) as conn:
        return conn
     