"""REST API awal untuk Sistem Presensi dan Pengelolaan Nilai Mahasiswa."""
from typing import Literal

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app.db import engine

app = FastAPI(
    title="API Presensi dan Nilai Mahasiswa - Kelompok 4",
    version="1.0.0",
    description=(
        "API proyek PjBL Kelompok 4. Dokumentasi interaktif tersedia pada /docs. "
        "Gunakan data dummy untuk pengujian awal."
    ),
)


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


@app.get("/api/v1/mahasiswa", tags=["Mahasiswa"])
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
        params["search"] = f"%{q}%"
    sql += " ORDER BY nim LIMIT :limit OFFSET :offset"
    with engine.connect() as connection:
        rows = connection.execute(text(sql), params).fetchall()
    return {"data": [row_to_dict(row) for row in rows], "limit": limit, "offset": offset}


@app.post("/api/v1/mahasiswa", status_code=201, tags=["Mahasiswa"])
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


@app.get("/api/v1/mahasiswa/{id_mahasiswa}", tags=["Mahasiswa"])
def get_mahasiswa(id_mahasiswa: int):
    with engine.connect() as connection:
        row = connection.execute(
            text("SELECT * FROM mahasiswa WHERE id_mahasiswa = :id"),
            {"id": id_mahasiswa},
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Mahasiswa tidak ditemukan")
    return row_to_dict(row)


@app.put("/api/v1/mahasiswa/{id_mahasiswa}", tags=["Mahasiswa"])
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


@app.delete("/api/v1/mahasiswa/{id_mahasiswa}", tags=["Mahasiswa"])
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


@app.get("/api/v1/kelas/{id_kelas}/presensi/rekap", tags=["Presensi"])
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


@app.get("/api/v1/kelas/{id_kelas}/nilai", tags=["Nilai"])
def list_nilai_kelas(id_kelas: int):
    with engine.connect() as connection:
        rows = connection.execute(text("""
            SELECT m.nim, m.nama_lengkap, n.nilai_tugas, n.nilai_uts,
                   n.nilai_uas, n.nilai_akhir, n.nilai_huruf
            FROM nilai n
            JOIN peserta_kelas pk ON pk.id_peserta_kelas = n.id_peserta_kelas
            JOIN mahasiswa m ON m.id_mahasiswa = pk.id_mahasiswa
            WHERE pk.id_kelas = :id_kelas
            ORDER BY m.nim
        """), {"id_kelas": id_kelas}).fetchall()
    return {"id_kelas": id_kelas, "data": [row_to_dict(row) for row in rows]}
