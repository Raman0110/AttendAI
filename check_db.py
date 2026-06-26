import psycopg2
from urllib.parse import urlparse, unquote

DATABASE_URL = 'postgresql://postgres:Nepal%40123@localhost:5432/attendai'
parsed = urlparse(DATABASE_URL)
password = unquote(parsed.password)

conn = psycopg2.connect(
    host=parsed.hostname,
    port=parsed.port,
    database=parsed.path[1:],
    user=parsed.username,
    password=password
)
cur = conn.cursor()

# Check if alembic_version table exists
cur.execute("""
    SELECT EXISTS (
        SELECT FROM information_schema.tables 
        WHERE table_name = 'alembic_version'
    )
""")
exists = cur.fetchone()[0]
print(f'alembic_version table exists: {exists}')

if exists:
    cur.execute('SELECT version_num FROM alembic_version;')
    result = cur.fetchone()
    print(f'Current alembic_version: {result[0] if result else "No version found"}')
else:
    print('No alembic_version table found')

cur.close()
conn.close()
