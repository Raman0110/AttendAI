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

# Delete the old version entry
cur.execute('DELETE FROM alembic_version;')
conn.commit()

print('Cleared alembic_version table')

cur.close()
conn.close()
