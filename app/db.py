"""Konfigurasi koneksi MySQL dan connection pool aplikasi."""
import os

from dotenv import load_dotenv
from sqlalchemy import URL, create_engine

load_dotenv()

DB_USER = os.getenv("DB_USER", "presensi_app")
DB_PASSWORD = os.getenv("DB_PASSWORD")
DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
DB_PORT = int(os.getenv("DB_PORT", "3306"))
DB_NAME = os.getenv("DB_NAME", "db_presensi_nilai")

if not DB_PASSWORD:
    raise RuntimeError(
        "DB_PASSWORD belum diatur. Salin .env.example menjadi .env "
        "dan isi kredensial user MySQL khusus aplikasi."
    )

# URL.create menangani karakter khusus pada password tanpa perlu encoding manual.
DATABASE_URL = URL.create(
    drivername="mysql+pymysql",
    username=DB_USER,
    password=DB_PASSWORD,
    host=DB_HOST,
    port=DB_PORT,
    database=DB_NAME,
    query={"charset": "utf8mb4"},
)

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
    pool_size=int(os.getenv("DB_POOL_SIZE", "5")),
    max_overflow=int(os.getenv("DB_MAX_OVERFLOW", "10")),
    pool_recycle=int(os.getenv("DB_POOL_RECYCLE", "1800")),
    pool_timeout=int(os.getenv("DB_POOL_TIMEOUT", "30")),
)
