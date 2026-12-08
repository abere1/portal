import getpass
import psycopg
from pwdlib import PasswordHash
from config import DATABASE_URL

hasher = PasswordHash.recommended()

email = input("Admin email: ").strip()
password = getpass.getpass("Admin password: ")

with psycopg.connect(DATABASE_URL) as conn:
    conn.execute(
        """
        INSERT INTO users (first_name, last_name, email, password_hash, role, date_of_birth)
        VALUES ('System', 'Admin', %s, %s, 'admin', '2000-01-01')
        ON CONFLICT (email) DO NOTHING
        """,
        (email, hasher.hash(password)),
    )
print("Done")





