
import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

# Lokasi utama proyek
BASE_DIR = Path(__file__).resolve().parent

# Konfigurasi lokal
load_dotenv(BASE_DIR / ".env")


def get_database_config():
    """Membaca konfigurasi lokal atau Streamlit Secrets."""

    secrets = {}

    try:
        import streamlit as st

        if "database" in st.secrets:
            secrets = dict(st.secrets["database"])
    except Exception:
        pass

    keys = [
        "DB_HOST",
        "DB_PORT",
        "DB_USER",
        "DB_PASSWORD",
        "DB_NAME",
        "DB_SSL_CA",
    ]

    config = {
        key: os.getenv(key) or secrets.get(key)
        for key in keys
    }

    required = keys[:5]
    missing = [key for key in required if not config.get(key)]

    if missing:
        raise ValueError(
            "Konfigurasi database belum lengkap: "
            + ", ".join(missing)
        )

    config["DB_PORT"] = int(config["DB_PORT"])
    return config


config = get_database_config()

# URL koneksi
DATABASE_URL = URL.create(
    drivername="mysql+pymysql",
    username=config["DB_USER"],
    password=config["DB_PASSWORD"],
    host=config["DB_HOST"],
    port=config["DB_PORT"],
    database=config["DB_NAME"],
)

# TLS diwajibkan untuk koneksi TiDB Cloud.
is_remote = config["DB_HOST"] not in (
    "127.0.0.1",
    "localhost",
)

connect_args = {
    "connect_timeout": 10,
}

if is_remote:
    ca_path = config.get("DB_SSL_CA") or str(
        BASE_DIR / "certs" / "ca.pem"
    )

    if not Path(ca_path).is_file():
        raise FileNotFoundError(
            "Sertifikat CA tidak ditemukan: " + ca_path
        )

    connect_args.update({
        "ssl": {"ca": ca_path},
        "ssl_verify_cert": True,
        "ssl_verify_identity": True,
    })

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
    pool_recycle=1800,
    pool_timeout=30,
    connect_args=connect_args,
)


def test_connection():
    try:
        with engine.connect() as connection:
            result = connection.execute(
                text("SELECT DATABASE()")
            )
            print("Koneksi berhasil!")
            print("Database aktif:", result.scalar())

    except Exception as error:
        print("Koneksi gagal:", error)


if __name__ == "__main__":
    test_connection()
