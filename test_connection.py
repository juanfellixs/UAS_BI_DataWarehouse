
from sqlalchemy import create_engine, text

DB_USER = "root"
DB_PASSWORD = "root"
DB_HOST = "127.0.0.1"
DB_PORT = 3306

connection_url = (
    f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}"
    f"@{DB_HOST}:{DB_PORT}/"
)

try:
    engine = create_engine(connection_url)

    with engine.connect() as connection:
        result = connection.execute(text(
            "SELECT VERSION(), CURRENT_USER(), NOW()"
        ))

        row = result.fetchone()

        print("KONEKSI MYSQL BERHASIL")
        print("Versi MySQL :", row[0])
        print("User        :", row[1])
        print("Waktu       :", row[2])

except Exception as error:
    print("KONEKSI MYSQL GAGAL")
    print(error)
