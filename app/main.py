"""REST API awal untuk Sistem Presensi dan Pengelolaan Nilai Mahasiswa."""
from typing import Literal
import base64
import hashlib
import hmac
import os
import secrets
import time
from collections import defaultdict, deque
from datetime import date
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from starlette.middleware.sessions import SessionMiddleware

from app.db import engine

# Kredensial admin dan secret sesi dibuat secara lokal melalui setup_security.py.
SESSION_SECRET = os.getenv("SESSION_SECRET", "").strip()
ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "admin").strip()
ADMIN_PASSWORD_HASH = os.getenv("ADMIN_PASSWORD_HASH", "").strip()
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "false").lower() == "true"

if len(SESSION_SECRET) < 32:
    raise RuntimeError(
        "SESSION_SECRET belum dikonfigurasi atau terlalu pendek. "
        "Jalankan: python setup_security.py"
    )
if not ADMIN_PASSWORD_HASH.startswith("scrypt$"):
    raise RuntimeError(
        "ADMIN_PASSWORD_HASH belum dikonfigurasi. Jalankan: python setup_security.py"
    )

app = FastAPI(
    title="API Presensi dan Nilai Mahasiswa - Kelompok 4",
    version="1.0.0",
    description=(
        "API proyek PjBL Kelompok 4. Seluruh endpoint data memerlukan sesi admin. "
        "Gunakan data dummy untuk pengujian awal."
    ),
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)
app.add_middleware(
    SessionMiddleware,
    secret_key=SESSION_SECRET,
    session_cookie="akademika_session",
    max_age=4 * 60 * 60,
    same_site="lax",
    https_only=COOKIE_SECURE,
)

# Pembatasan login sederhana untuk penggunaan lokal satu proses.
_LOGIN_FAILURES = defaultdict(deque)
_LOGIN_WINDOW_SECONDS = 15 * 60
_LOGIN_MAX_FAILURES = 5


def _verify_password(password: str, encoded_hash: str) -> bool:
    """Memverifikasi kata sandi dengan scrypt; tidak menyimpan kata sandi teks asli."""
    try:
        scheme, n_text, r_text, p_text, salt_text, digest_text = encoded_hash.split("$")
        if scheme != "scrypt":
            return False
        n, r, p = int(n_text), int(r_text), int(p_text)
        salt = base64.b64decode(salt_text.encode("ascii"), validate=True)
        expected = base64.b64decode(digest_text.encode("ascii"), validate=True)
        actual = hashlib.scrypt(
            password.encode("utf-8"), salt=salt, n=n, r=r, p=p,
            dklen=len(expected), maxmem=64 * 1024 * 1024,
        )
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError, UnicodeError):
        return False


def _check_csrf_token(request: Request) -> None:
    expected = request.session.get("csrf_token")
    supplied = request.headers.get("x-csrf-token", "")
    if not expected or not supplied or not hmac.compare_digest(expected, supplied):
        raise HTTPException(status_code=403, detail="Token keamanan tidak valid. Muat ulang halaman lalu coba lagi.")


def require_auth(request: Request):
    username = request.session.get("user")
    if not username:
        raise HTTPException(status_code=401, detail="Sesi berakhir. Silakan masuk kembali.")
    return username


def require_csrf(request: Request, username: str = Depends(require_auth)):
    _check_csrf_token(request)
    return username


class LoginPayload(BaseModel):
    username: str = Field(min_length=1, max_length=80)
    password: str = Field(min_length=12, max_length=128)


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    response.headers.setdefault(
        "Content-Security-Policy",
        "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
        "font-src 'self' https://fonts.gstatic.com; img-src 'self' data:; connect-src 'self'; "
        "object-src 'none'; base-uri 'self'; frame-ancestors 'none'; form-action 'self'",
    )
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
        response.headers["Pragma"] = "no-cache"
    if COOKIE_SECURE:
        response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
    return response


@app.get("/api/v1/auth/csrf", tags=["Autentikasi"])
def get_csrf_token(request: Request):
    token = request.session.get("csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        request.session["csrf_token"] = token
    return {"csrf_token": token}


@app.post("/api/v1/auth/login", tags=["Autentikasi"])
def login(payload: LoginPayload, request: Request):
    _check_csrf_token(request)
    client_ip = request.client.host if request.client else "unknown"
    failures = _LOGIN_FAILURES[client_ip]
    now = time.monotonic()
    while failures and now - failures[0] > _LOGIN_WINDOW_SECONDS:
        failures.popleft()
    if len(failures) >= _LOGIN_MAX_FAILURES:
        raise HTTPException(status_code=429, detail="Terlalu banyak percobaan login. Coba lagi setelah 15 menit.", headers={"Retry-After": "900"})

    username_ok = hmac.compare_digest(payload.username.encode("utf-8"), ADMIN_USERNAME.encode("utf-8"))
    password_ok = _verify_password(payload.password, ADMIN_PASSWORD_HASH)
    if not (username_ok and password_ok):
        failures.append(now)
        raise HTTPException(status_code=401, detail="Nama pengguna atau kata sandi tidak sesuai.")

    _LOGIN_FAILURES.pop(client_ip, None)
    request.session.clear()  # Rotasi sesi setelah autentikasi berhasil.
    request.session["user"] = ADMIN_USERNAME
    request.session["csrf_token"] = secrets.token_urlsafe(32)
    return {"authenticated": True, "username": ADMIN_USERNAME, "csrf_token": request.session["csrf_token"]}


@app.get("/api/v1/auth/me", tags=["Autentikasi"])
def auth_me(username: str = Depends(require_auth)):
    return {"authenticated": True, "username": username}


@app.post("/api/v1/auth/logout", tags=["Autentikasi"])
def logout(request: Request, username: str = Depends(require_csrf)):
    request.session.clear()
    return {"authenticated": False, "message": "Anda berhasil keluar."}


class MahasiswaCreate(BaseModel):
    nim: str = Field(min_length=1, max_length=20)
    nama_lengkap: str = Field(min_length=1, max_length=100)
    email: str | None = Field(default=None, max_length=100)
    program_studi: str = Field(min_length=1, max_length=100)
    angkatan: int = Field(ge=2000, le=2100)
    status_mahasiswa: Literal["Aktif", "Cuti", "Lulus"] = "Aktif"


class MahasiswaUpdate(MahasiswaCreate):
    pass


class PresensiItem(BaseModel):
    id_peserta_kelas: int = Field(gt=0)
    status_kehadiran: Literal["Hadir", "Izin", "Sakit", "Alpa"]
    keterangan: str | None = Field(default=None, max_length=255)


class PresensiBatch(BaseModel):
    items: list[PresensiItem] = Field(min_length=1)


def row_to_dict(row):
    return dict(row._mapping) if row is not None else None


@app.get("/api/v1/health", tags=["Sistem"])
def health_check():
    """Memeriksa status API dan koneksi database."""
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return {"status": "ok", "database": "connected"}
    except SQLAlchemyError:
        raise HTTPException(status_code=503, detail="Database tidak dapat dihubungi")


@app.get("/api/v1/mahasiswa", tags=["Mahasiswa"], dependencies=[Depends(require_auth)])
def list_mahasiswa(
    q: str | None = Query(default=None, description="Cari NIM atau nama mahasiswa"),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
):
    sql = """
        SELECT id_mahasiswa, nim, nama_lengkap, email, program_studi,
               angkatan, status_mahasiswa, created_at, updated_at
        FROM mahasiswa
    """
    params = {"limit": limit, "offset": offset}
    if q:
        sql += " WHERE nim LIKE :search OR nama_lengkap LIKE :search"
        params["search"] = f"{q}%"
    sql += " ORDER BY nim LIMIT :limit OFFSET :offset"
    with engine.connect() as connection:
        rows = connection.execute(text(sql), params).fetchall()
    return {"data": [row_to_dict(row) for row in rows], "limit": limit, "offset": offset}


@app.post("/api/v1/mahasiswa", status_code=201, tags=["Mahasiswa"], dependencies=[Depends(require_csrf)])
def create_mahasiswa(payload: MahasiswaCreate):
    sql = text("""
        INSERT INTO mahasiswa
            (nim, nama_lengkap, email, program_studi, angkatan, status_mahasiswa)
        VALUES
            (:nim, :nama_lengkap, :email, :program_studi, :angkatan, :status_mahasiswa)
    """)
    try:
        with engine.begin() as connection:
            result = connection.execute(sql, payload.model_dump())
            new_id = result.lastrowid
            row = connection.execute(
                text("SELECT * FROM mahasiswa WHERE id_mahasiswa = :id"),
                {"id": new_id},
            ).fetchone()
        return row_to_dict(row)
    except IntegrityError:
        raise HTTPException(status_code=409, detail="NIM atau email sudah digunakan")


@app.get("/api/v1/mahasiswa/{id_mahasiswa}", tags=["Mahasiswa"], dependencies=[Depends(require_auth)])
def get_mahasiswa(id_mahasiswa: int):
    with engine.connect() as connection:
        row = connection.execute(
            text("SELECT * FROM mahasiswa WHERE id_mahasiswa = :id"),
            {"id": id_mahasiswa},
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Mahasiswa tidak ditemukan")
    return row_to_dict(row)


@app.put("/api/v1/mahasiswa/{id_mahasiswa}", tags=["Mahasiswa"], dependencies=[Depends(require_csrf)])
def update_mahasiswa(id_mahasiswa: int, payload: MahasiswaUpdate):
    params = payload.model_dump()
    params["id"] = id_mahasiswa
    try:
        with engine.begin() as connection:
            result = connection.execute(text("""
                UPDATE mahasiswa
                SET nim = :nim, nama_lengkap = :nama_lengkap, email = :email,
                    program_studi = :program_studi, angkatan = :angkatan,
                    status_mahasiswa = :status_mahasiswa
                WHERE id_mahasiswa = :id
            """), params)
            if result.rowcount == 0:
                exists = connection.execute(
                    text("SELECT 1 FROM mahasiswa WHERE id_mahasiswa = :id"),
                    {"id": id_mahasiswa},
                ).fetchone()
                if exists is None:
                    raise HTTPException(status_code=404, detail="Mahasiswa tidak ditemukan")
            row = connection.execute(
                text("SELECT * FROM mahasiswa WHERE id_mahasiswa = :id"),
                {"id": id_mahasiswa},
            ).fetchone()
        return row_to_dict(row)
    except IntegrityError:
        raise HTTPException(status_code=409, detail="NIM atau email sudah digunakan")


@app.delete("/api/v1/mahasiswa/{id_mahasiswa}", tags=["Mahasiswa"], dependencies=[Depends(require_csrf)])
def delete_mahasiswa(id_mahasiswa: int):
    try:
        with engine.begin() as connection:
            result = connection.execute(
                text("DELETE FROM mahasiswa WHERE id_mahasiswa = :id"),
                {"id": id_mahasiswa},
            )
            if result.rowcount == 0:
                raise HTTPException(status_code=404, detail="Mahasiswa tidak ditemukan")
        return {"message": "Data mahasiswa berhasil dihapus"}
    except IntegrityError:
        raise HTTPException(
            status_code=409,
            detail="Mahasiswa masih terhubung dengan data peserta kelas; penghapusan ditolak",
        )


@app.post(
    "/api/v1/kelas/{id_kelas}/pertemuan/{id_pertemuan}/presensi/batch",
    status_code=201,
    tags=["Presensi"],
    dependencies=[Depends(require_csrf)],
)
def create_presensi_batch(id_kelas: int, id_pertemuan: int, payload: PresensiBatch):
    """Menyimpan satu batch presensi secara atomik dalam satu transaksi."""
    participant_ids = [item.id_peserta_kelas for item in payload.items]
    if len(participant_ids) != len(set(participant_ids)):
        raise HTTPException(status_code=422, detail="Peserta yang sama tercantum lebih dari sekali")

    try:
        # engine.begin() menjalankan COMMIT jika seluruh operasi berhasil;
        # jika exception terjadi, SQLAlchemy menjalankan ROLLBACK.
        with engine.begin() as connection:
            meeting = connection.execute(text("""
                SELECT id_pertemuan FROM pertemuan
                WHERE id_pertemuan = :id_pertemuan AND id_kelas = :id_kelas
            """), {"id_pertemuan": id_pertemuan, "id_kelas": id_kelas}).fetchone()
            if meeting is None:
                raise HTTPException(status_code=404, detail="Pertemuan tidak ditemukan pada kelas tersebut")

            active_ids = set(connection.execute(text("""
                SELECT id_peserta_kelas FROM peserta_kelas
                WHERE id_kelas = :id_kelas AND status_peserta = 'Aktif'
            """), {"id_kelas": id_kelas}).scalars().all())
            unknown_ids = sorted(set(participant_ids) - active_ids)
            if unknown_ids:
                raise HTTPException(
                    status_code=422,
                    detail={"message": "Ada peserta yang tidak aktif atau bukan anggota kelas", "ids": unknown_ids},
                )

            insert_sql = text("""
                INSERT INTO presensi
                    (id_peserta_kelas, id_pertemuan, id_kelas, status_kehadiran, keterangan)
                VALUES
                    (:id_peserta_kelas, :id_pertemuan, :id_kelas, :status_kehadiran, :keterangan)
            """)
            values = [
                {
                    "id_peserta_kelas": item.id_peserta_kelas,
                    "id_pertemuan": id_pertemuan,
                    "id_kelas": id_kelas,
                    "status_kehadiran": item.status_kehadiran,
                    "keterangan": item.keterangan,
                }
                for item in payload.items
            ]
            connection.execute(insert_sql, values)
        return {"message": "Presensi batch berhasil disimpan", "jumlah": len(values)}
    except IntegrityError:
        raise HTTPException(
            status_code=409,
            detail="Presensi duplikat atau melanggar relasi database; seluruh batch dibatalkan",
        )


@app.get("/api/v1/kelas/{id_kelas}/presensi/rekap", tags=["Presensi"], dependencies=[Depends(require_auth)])
def recap_presensi(id_kelas: int):
    with engine.connect() as connection:
        kelas = connection.execute(
            text("SELECT id_kelas FROM kelas WHERE id_kelas = :id"), {"id": id_kelas}
        ).fetchone()
        if kelas is None:
            raise HTTPException(status_code=404, detail="Kelas tidak ditemukan")
        rows = connection.execute(text("""
            SELECT m.nim, m.nama_lengkap,
                   SUM(CASE WHEN p.status_kehadiran = 'Hadir' THEN 1 ELSE 0 END) AS hadir,
                   SUM(CASE WHEN p.status_kehadiran = 'Izin' THEN 1 ELSE 0 END) AS izin,
                   SUM(CASE WHEN p.status_kehadiran = 'Sakit' THEN 1 ELSE 0 END) AS sakit,
                   SUM(CASE WHEN p.status_kehadiran = 'Alpa' THEN 1 ELSE 0 END) AS alpa,
                   COUNT(p.id_presensi) AS total_catatan
            FROM peserta_kelas pk
            JOIN mahasiswa m ON m.id_mahasiswa = pk.id_mahasiswa
            LEFT JOIN presensi p ON p.id_peserta_kelas = pk.id_peserta_kelas
            WHERE pk.id_kelas = :id_kelas
            GROUP BY m.id_mahasiswa, m.nim, m.nama_lengkap
            ORDER BY m.nim
        """), {"id_kelas": id_kelas}).fetchall()
    return {"id_kelas": id_kelas, "data": [row_to_dict(row) for row in rows]}


@app.get("/api/v1/kelas/{id_kelas}/nilai", tags=["Nilai"], dependencies=[Depends(require_auth)])
def list_nilai_kelas(id_kelas: int):
    with engine.connect() as connection:
        rows = connection.execute(text("""
            SELECT pk.id_peserta_kelas, m.nim, m.nama_lengkap,
                   n.nilai_tugas, n.nilai_uts, n.nilai_uas,
                   n.nilai_akhir, n.nilai_huruf
            FROM peserta_kelas pk
            JOIN mahasiswa m ON m.id_mahasiswa = pk.id_mahasiswa
            LEFT JOIN nilai n ON n.id_peserta_kelas = pk.id_peserta_kelas
            WHERE pk.id_kelas = :id_kelas AND pk.status_peserta = 'Aktif'
            ORDER BY m.nim
        """), {"id_kelas": id_kelas}).fetchall()
    return {"id_kelas": id_kelas, "data": [row_to_dict(row) for row in rows]}



# ============================================================
# MASTER DATA DAN OPERASIONAL AKADEMIK (DASHBOARD PRO)
# Seluruh endpoint data memerlukan sesi admin; operasi tulis juga CSRF.
# ============================================================

class MataKuliahPayload(BaseModel):
    kode_mk: str = Field(min_length=1, max_length=15)
    nama_mk: str = Field(min_length=1, max_length=100)
    sks: int = Field(ge=1, le=6)
    semester_rekomendasi: int | None = Field(default=None, ge=1, le=14)


class KelasPayload(BaseModel):
    id_mk: int = Field(gt=0)
    kode_kelas: str = Field(min_length=1, max_length=10)
    semester_akademik: Literal["Ganjil", "Genap"]
    tahun_ajaran: str = Field(pattern=r"^20\d{2}/20\d{2}$", min_length=9, max_length=9)
    nama_dosen: str = Field(min_length=1, max_length=100)
    kapasitas: int = Field(ge=1, le=500)


class PesertaKelasPayload(BaseModel):
    id_mahasiswa: int = Field(gt=0)


class StatusPesertaPayload(BaseModel):
    status_peserta: Literal["Aktif", "Mengundurkan Diri"]


class PertemuanPayload(BaseModel):
    pertemuan_ke: int = Field(ge=1, le=32)
    tanggal: date
    materi: str | None = Field(default=None, max_length=150)


class NilaiPayload(BaseModel):
    nilai_tugas: float | None = Field(default=None, ge=0, le=100)
    nilai_uts: float | None = Field(default=None, ge=0, le=100)
    nilai_uas: float | None = Field(default=None, ge=0, le=100)
    nilai_akhir: float | None = Field(default=None, ge=0, le=100)
    nilai_huruf: str | None = Field(default=None, min_length=1, max_length=2)


@app.get("/api/v1/mata-kuliah", tags=["Mata Kuliah"], dependencies=[Depends(require_auth)])
def list_mata_kuliah():
    with engine.connect() as connection:
        rows = connection.execute(text("""
            SELECT id_mk, kode_mk, nama_mk, sks, semester_rekomendasi
            FROM mata_kuliah ORDER BY kode_mk
        """)).fetchall()
    return {"data": [row_to_dict(row) for row in rows]}


@app.post("/api/v1/mata-kuliah", status_code=201, tags=["Mata Kuliah"], dependencies=[Depends(require_csrf)])
def create_mata_kuliah(payload: MataKuliahPayload):
    try:
        with engine.begin() as connection:
            result = connection.execute(text("""
                INSERT INTO mata_kuliah (kode_mk, nama_mk, sks, semester_rekomendasi)
                VALUES (:kode_mk, :nama_mk, :sks, :semester_rekomendasi)
            """), payload.model_dump())
            row = connection.execute(text("SELECT * FROM mata_kuliah WHERE id_mk=:id"), {"id": result.lastrowid}).fetchone()
        return row_to_dict(row)
    except IntegrityError:
        raise HTTPException(status_code=409, detail="Kode mata kuliah sudah digunakan")


@app.put("/api/v1/mata-kuliah/{id_mk}", tags=["Mata Kuliah"], dependencies=[Depends(require_csrf)])
def update_mata_kuliah(id_mk: int, payload: MataKuliahPayload):
    try:
        with engine.begin() as connection:
            result = connection.execute(text("""
                UPDATE mata_kuliah SET kode_mk=:kode_mk, nama_mk=:nama_mk, sks=:sks,
                    semester_rekomendasi=:semester_rekomendasi WHERE id_mk=:id
            """), {**payload.model_dump(), "id": id_mk})
            row = connection.execute(text("SELECT * FROM mata_kuliah WHERE id_mk=:id"), {"id": id_mk}).fetchone()
            if row is None:
                raise HTTPException(status_code=404, detail="Mata kuliah tidak ditemukan")
        return row_to_dict(row)
    except IntegrityError:
        raise HTTPException(status_code=409, detail="Kode mata kuliah sudah digunakan atau data masih terhubung")


@app.delete("/api/v1/mata-kuliah/{id_mk}", tags=["Mata Kuliah"], dependencies=[Depends(require_csrf)])
def delete_mata_kuliah(id_mk: int):
    try:
        with engine.begin() as connection:
            result = connection.execute(text("DELETE FROM mata_kuliah WHERE id_mk=:id"), {"id": id_mk})
            if result.rowcount == 0:
                raise HTTPException(status_code=404, detail="Mata kuliah tidak ditemukan")
        return {"message": "Mata kuliah berhasil dihapus"}
    except IntegrityError:
        raise HTTPException(status_code=409, detail="Mata kuliah masih digunakan oleh kelas")


@app.get("/api/v1/kelas", tags=["Kelas"], dependencies=[Depends(require_auth)])
def list_kelas():
    with engine.connect() as connection:
        rows = connection.execute(text("""
            SELECT k.id_kelas, k.id_mk, mk.kode_mk, mk.nama_mk, k.kode_kelas,
                   k.semester_akademik, k.tahun_ajaran, k.nama_dosen, k.kapasitas,
                   COUNT(CASE WHEN pk.status_peserta='Aktif' THEN 1 END) AS jumlah_peserta
            FROM kelas k JOIN mata_kuliah mk ON mk.id_mk=k.id_mk
            LEFT JOIN peserta_kelas pk ON pk.id_kelas=k.id_kelas
            GROUP BY k.id_kelas, k.id_mk, mk.kode_mk, mk.nama_mk, k.kode_kelas,
                     k.semester_akademik, k.tahun_ajaran, k.nama_dosen, k.kapasitas
            ORDER BY mk.kode_mk, k.kode_kelas
        """)).fetchall()
    return {"data": [row_to_dict(row) for row in rows]}


@app.post("/api/v1/kelas", status_code=201, tags=["Kelas"], dependencies=[Depends(require_csrf)])
def create_kelas(payload: KelasPayload):
    try:
        with engine.begin() as connection:
            result = connection.execute(text("""
                INSERT INTO kelas (id_mk, kode_kelas, semester_akademik, tahun_ajaran, nama_dosen, kapasitas)
                VALUES (:id_mk, :kode_kelas, :semester_akademik, :tahun_ajaran, :nama_dosen, :kapasitas)
            """), payload.model_dump())
            row = connection.execute(text("SELECT * FROM kelas WHERE id_kelas=:id"), {"id": result.lastrowid}).fetchone()
        return row_to_dict(row)
    except IntegrityError:
        raise HTTPException(status_code=409, detail="Mata kuliah tidak ditemukan atau penawaran kelas sudah ada")


@app.put("/api/v1/kelas/{id_kelas}", tags=["Kelas"], dependencies=[Depends(require_csrf)])
def update_kelas(id_kelas: int, payload: KelasPayload):
    try:
        with engine.begin() as connection:
            connection.execute(text("""
                UPDATE kelas SET id_mk=:id_mk, kode_kelas=:kode_kelas,
                    semester_akademik=:semester_akademik, tahun_ajaran=:tahun_ajaran,
                    nama_dosen=:nama_dosen, kapasitas=:kapasitas WHERE id_kelas=:id
            """), {**payload.model_dump(), "id": id_kelas})
            row = connection.execute(text("SELECT * FROM kelas WHERE id_kelas=:id"), {"id": id_kelas}).fetchone()
            if row is None:
                raise HTTPException(status_code=404, detail="Kelas tidak ditemukan")
        return row_to_dict(row)
    except IntegrityError:
        raise HTTPException(status_code=409, detail="Data kelas duplikat atau terhubung dengan data akademik")


@app.delete("/api/v1/kelas/{id_kelas}", tags=["Kelas"], dependencies=[Depends(require_csrf)])
def delete_kelas(id_kelas: int):
    try:
        with engine.begin() as connection:
            result = connection.execute(text("DELETE FROM kelas WHERE id_kelas=:id"), {"id": id_kelas})
            if result.rowcount == 0:
                raise HTTPException(status_code=404, detail="Kelas tidak ditemukan")
        return {"message": "Kelas berhasil dihapus"}
    except IntegrityError:
        raise HTTPException(status_code=409, detail="Kelas masih memiliki peserta atau pertemuan")


@app.get("/api/v1/kelas/{id_kelas}/peserta", tags=["Peserta Kelas"], dependencies=[Depends(require_auth)])
def list_peserta_kelas(id_kelas: int):
    with engine.connect() as connection:
        rows = connection.execute(text("""
            SELECT pk.id_peserta_kelas, pk.id_kelas, pk.id_mahasiswa, pk.tanggal_daftar,
                   pk.status_peserta, m.nim, m.nama_lengkap, m.program_studi
            FROM peserta_kelas pk JOIN mahasiswa m ON m.id_mahasiswa=pk.id_mahasiswa
            WHERE pk.id_kelas=:id_kelas ORDER BY m.nim
        """), {"id_kelas": id_kelas}).fetchall()
    return {"data": [row_to_dict(row) for row in rows]}


@app.post("/api/v1/kelas/{id_kelas}/peserta", status_code=201, tags=["Peserta Kelas"], dependencies=[Depends(require_csrf)])
def enroll_peserta(id_kelas: int, payload: PesertaKelasPayload):
    try:
        with engine.begin() as connection:
            cls = connection.execute(text("SELECT kapasitas FROM kelas WHERE id_kelas=:id"), {"id": id_kelas}).fetchone()
            if cls is None:
                raise HTTPException(status_code=404, detail="Kelas tidak ditemukan")
            count = connection.execute(text("SELECT COUNT(*) FROM peserta_kelas WHERE id_kelas=:id AND status_peserta='Aktif'"), {"id": id_kelas}).scalar_one()
            if count >= cls.kapasitas:
                raise HTTPException(status_code=409, detail="Kapasitas kelas sudah penuh")
            result = connection.execute(text("""
                INSERT INTO peserta_kelas (id_kelas, id_mahasiswa, tanggal_daftar, status_peserta)
                VALUES (:id_kelas, :id_mahasiswa, CURRENT_DATE, 'Aktif')
            """), {"id_kelas": id_kelas, "id_mahasiswa": payload.id_mahasiswa})
            row = connection.execute(text("SELECT * FROM peserta_kelas WHERE id_peserta_kelas=:id"), {"id": result.lastrowid}).fetchone()
        return row_to_dict(row)
    except IntegrityError:
        raise HTTPException(status_code=409, detail="Mahasiswa tidak ditemukan atau sudah terdaftar di kelas")


@app.put("/api/v1/peserta-kelas/{id_peserta_kelas}/status", tags=["Peserta Kelas"], dependencies=[Depends(require_csrf)])
def update_peserta_status(id_peserta_kelas: int, payload: StatusPesertaPayload):
    with engine.begin() as connection:
        result = connection.execute(text("UPDATE peserta_kelas SET status_peserta=:status WHERE id_peserta_kelas=:id"),
                                    {"status": payload.status_peserta, "id": id_peserta_kelas})
        if result.rowcount == 0:
            exists = connection.execute(text("SELECT 1 FROM peserta_kelas WHERE id_peserta_kelas=:id"), {"id": id_peserta_kelas}).fetchone()
            if exists is None:
                raise HTTPException(status_code=404, detail="Peserta kelas tidak ditemukan")
    return {"message": "Status peserta berhasil diperbarui"}


@app.get("/api/v1/kelas/{id_kelas}/pertemuan", tags=["Pertemuan"], dependencies=[Depends(require_auth)])
def list_pertemuan(id_kelas: int):
    """Daftar pertemuan beserta jumlah catatan presensi yang terhubung."""
    with engine.connect() as connection:
        rows = connection.execute(text("""
            SELECT p.id_pertemuan, p.id_kelas, p.pertemuan_ke, p.tanggal, p.materi,
                   COUNT(pr.id_presensi) AS jumlah_presensi
            FROM pertemuan p
            LEFT JOIN presensi pr
                ON pr.id_pertemuan=p.id_pertemuan AND pr.id_kelas=p.id_kelas
            WHERE p.id_kelas=:id_kelas
            GROUP BY p.id_pertemuan, p.id_kelas, p.pertemuan_ke, p.tanggal, p.materi
            ORDER BY p.pertemuan_ke
        """), {"id_kelas": id_kelas}).fetchall()
    return {"data": [row_to_dict(row) for row in rows]}


@app.delete("/api/v1/kelas/{id_kelas}/pertemuan/{id_pertemuan}", tags=["Pertemuan"], dependencies=[Depends(require_csrf)])
def delete_pertemuan(id_kelas: int, id_pertemuan: int):
    """Hapus pertemuan hanya jika belum memiliki catatan presensi."""
    try:
        with engine.begin() as connection:
            meeting = connection.execute(text("""
                SELECT id_pertemuan FROM pertemuan
                WHERE id_pertemuan=:id_pertemuan AND id_kelas=:id_kelas
            """), {"id_pertemuan": id_pertemuan, "id_kelas": id_kelas}).fetchone()
            if meeting is None:
                raise HTTPException(status_code=404, detail="Pertemuan tidak ditemukan pada kelas tersebut")

            attendance_count = connection.execute(text("""
                SELECT COUNT(*) FROM presensi
                WHERE id_pertemuan=:id_pertemuan AND id_kelas=:id_kelas
            """), {"id_pertemuan": id_pertemuan, "id_kelas": id_kelas}).scalar_one()
            if attendance_count:
                raise HTTPException(
                    status_code=409,
                    detail=(
                        f"Pertemuan tidak dapat dihapus karena sudah memiliki {attendance_count} "
                        "catatan presensi. Riwayat presensi harus dikelola terlebih dahulu."
                    ),
                )

            connection.execute(text("""
                DELETE FROM pertemuan
                WHERE id_pertemuan=:id_pertemuan AND id_kelas=:id_kelas
            """), {"id_pertemuan": id_pertemuan, "id_kelas": id_kelas})
        return {"message": "Pertemuan berhasil dihapus"}
    except IntegrityError:
        raise HTTPException(
            status_code=409,
            detail="Pertemuan masih memiliki data akademik terkait dan tidak dapat dihapus.",
        )


@app.get("/api/v1/kelas/{id_kelas}/pertemuan/{id_pertemuan}/peserta-belum-presensi", tags=["Presensi"], dependencies=[Depends(require_auth)])
def list_peserta_belum_presensi(id_kelas: int, id_pertemuan: int):
    """Mengambil peserta aktif yang belum memiliki catatan pada pertemuan terpilih."""
    with engine.connect() as connection:
        meeting = connection.execute(text("""
            SELECT id_pertemuan FROM pertemuan
            WHERE id_pertemuan=:id_pertemuan AND id_kelas=:id_kelas
        """), {"id_pertemuan": id_pertemuan, "id_kelas": id_kelas}).fetchone()
        if meeting is None:
            raise HTTPException(status_code=404, detail="Pertemuan tidak ditemukan pada kelas tersebut")
        rows = connection.execute(text("""
            SELECT pk.id_peserta_kelas, m.nim, m.nama_lengkap
            FROM peserta_kelas pk
            JOIN mahasiswa m ON m.id_mahasiswa=pk.id_mahasiswa
            LEFT JOIN presensi p
                ON p.id_peserta_kelas=pk.id_peserta_kelas
               AND p.id_pertemuan=:id_pertemuan
            WHERE pk.id_kelas=:id_kelas
              AND pk.status_peserta='Aktif'
              AND p.id_presensi IS NULL
            ORDER BY m.nim
        """), {"id_kelas": id_kelas, "id_pertemuan": id_pertemuan}).fetchall()
    return {"data": [row_to_dict(row) for row in rows]}


@app.post("/api/v1/kelas/{id_kelas}/pertemuan", status_code=201, tags=["Pertemuan"], dependencies=[Depends(require_csrf)])
def create_pertemuan(id_kelas: int, payload: PertemuanPayload):
    try:
        with engine.begin() as connection:
            result = connection.execute(text("""
                INSERT INTO pertemuan (id_kelas, pertemuan_ke, tanggal, materi)
                VALUES (:id_kelas, :pertemuan_ke, :tanggal, :materi)
            """), {"id_kelas": id_kelas, **payload.model_dump()})
            row = connection.execute(text("SELECT * FROM pertemuan WHERE id_pertemuan=:id"), {"id": result.lastrowid}).fetchone()
        return row_to_dict(row)
    except IntegrityError:
        raise HTTPException(status_code=409, detail="Kelas tidak ditemukan atau nomor pertemuan sudah digunakan")


@app.put("/api/v1/nilai/{id_peserta_kelas}", tags=["Nilai"], dependencies=[Depends(require_csrf)])
def save_nilai(id_peserta_kelas: int, payload: NilaiPayload):
    try:
        with engine.begin() as connection:
            participant = connection.execute(text("SELECT id_peserta_kelas FROM peserta_kelas WHERE id_peserta_kelas=:id AND status_peserta='Aktif'"),
                                             {"id": id_peserta_kelas}).fetchone()
            if participant is None:
                raise HTTPException(status_code=404, detail="Peserta aktif tidak ditemukan")
            nilai_params = {"id_peserta_kelas": id_peserta_kelas, **payload.model_dump()}
            existing = connection.execute(
                text("SELECT id_nilai FROM nilai WHERE id_peserta_kelas=:id"),
                {"id": id_peserta_kelas},
            ).fetchone()
            if existing:
                connection.execute(text("""
                    UPDATE nilai SET nilai_tugas=:nilai_tugas, nilai_uts=:nilai_uts,
                        nilai_uas=:nilai_uas, nilai_akhir=:nilai_akhir,
                        nilai_huruf=:nilai_huruf WHERE id_peserta_kelas=:id_peserta_kelas
                """), nilai_params)
            else:
                connection.execute(text("""
                    INSERT INTO nilai (id_peserta_kelas, nilai_tugas, nilai_uts, nilai_uas, nilai_akhir, nilai_huruf)
                    VALUES (:id_peserta_kelas, :nilai_tugas, :nilai_uts, :nilai_uas, :nilai_akhir, :nilai_huruf)
                """), nilai_params)
            row = connection.execute(text("SELECT * FROM nilai WHERE id_peserta_kelas=:id"), {"id": id_peserta_kelas}).fetchone()
        return row_to_dict(row)
    except IntegrityError:
        raise HTTPException(status_code=409, detail="Data nilai tidak dapat disimpan")


# Dashboard web: disajikan dari origin yang sama dengan REST API.
# Dengan demikian, frontend tidak memerlukan konfigurasi CORS tambahan.
FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"

@app.get("/openapi.json", include_in_schema=False, dependencies=[Depends(require_auth)])
def protected_openapi():
    return JSONResponse(app.openapi())


@app.get("/docs", include_in_schema=False, dependencies=[Depends(require_auth)])
def protected_swagger_docs():
    return get_swagger_ui_html(openapi_url="/openapi.json", title="Dokumentasi API Akademika")


@app.get("/", include_in_schema=False)
def dashboard():
    return FileResponse(FRONTEND_DIR / "index.html")

app.mount("/assets", StaticFiles(directory=FRONTEND_DIR / "assets"), name="assets")
