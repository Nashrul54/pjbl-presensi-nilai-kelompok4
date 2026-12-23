# Daftar Endpoint REST API - Kelompok 4

**Base URL lokal:** `http://127.0.0.1:8000`  
**Versi API:** `v1`  
**Format request/response:** JSON dengan encoding UTF-8.

## A. Endpoint CRUD Mahasiswa

| No. | Method | Endpoint | Operasi | Deskripsi |
|---:|---|---|---|---|
| 1 | GET | `/api/v1/mahasiswa` | Read | Mengambil daftar mahasiswa; mendukung pencarian `q`, `limit`, dan `offset`. |
| 2 | POST | `/api/v1/mahasiswa` | Create | Menambahkan data mahasiswa baru. |
| 3 | GET | `/api/v1/mahasiswa/{id_mahasiswa}` | Read | Mengambil detail satu mahasiswa. |
| 4 | PUT | `/api/v1/mahasiswa/{id_mahasiswa}` | Update | Mengubah seluruh data utama mahasiswa. |
| 5 | DELETE | `/api/v1/mahasiswa/{id_mahasiswa}` | Delete | Menghapus mahasiswa jika belum memiliki relasi data akademik. |

## B. Endpoint master data dan proses akademik tambahan

| Method | Endpoint | Fungsi |
|---|---|---|
| GET/POST | `/api/v1/mata-kuliah` | Daftar dan tambah mata kuliah. |
| PUT/DELETE | `/api/v1/mata-kuliah/{id_mk}` | Ubah/hapus mata kuliah; penghapusan ditolak bila masih direferensikan kelas. |
| GET/POST | `/api/v1/kelas` | Daftar dan buat kelas berdasarkan mata kuliah. |
| PUT/DELETE | `/api/v1/kelas/{id_kelas}` | Ubah/hapus kelas; penghapusan ditolak bila masih memiliki peserta/pertemuan. |
| GET/POST | `/api/v1/kelas/{id_kelas}/peserta` | Melihat dan mendaftarkan mahasiswa ke kelas. |
| PUT | `/api/v1/peserta-kelas/{id_peserta_kelas}/status` | Mengubah status peserta. |
| GET/POST | `/api/v1/kelas/{id_kelas}/pertemuan` | Melihat dan membuat pertemuan kelas. GET juga menampilkan jumlah catatan presensi. |
| DELETE | `/api/v1/kelas/{id_kelas}/pertemuan/{id_pertemuan}` | Menghapus pertemuan hanya jika belum memiliki catatan presensi; jika sudah ada presensi, API mengembalikan 409 Conflict. |
| GET | `/api/v1/kelas/{id_kelas}/pertemuan/{id_pertemuan}/peserta-belum-presensi` | Daftar peserta aktif yang belum memiliki presensi pada pertemuan. |
| POST | `/api/v1/kelas/{id_kelas}/pertemuan/{id_pertemuan}/presensi/batch` | Memasukkan presensi secara atomik dalam satu transaksi database. |
| GET | `/api/v1/kelas/{id_kelas}/presensi/rekap` | Menampilkan rekap Hadir, Izin, Sakit, dan Alpa. |
| GET | `/api/v1/kelas/{id_kelas}/nilai` | Menampilkan peserta aktif beserta nilai yang tersedia. |
| PUT | `/api/v1/nilai/{id_peserta_kelas}` | Menyimpan atau memperbarui nilai peserta kelas. |
| GET | `/api/v1/health` | Memeriksa status API dan koneksi database. |

## C. Skema request utama

### POST `/api/v1/mahasiswa`

```json
{
  "nim": "DUMMY24005",
  "nama_lengkap": "Eka Contoh",
  "email": "eka.dummy@example.test",
  "program_studi": "Teknik Informatika",
  "angkatan": 2024,
  "status_mahasiswa": "Aktif"
}
```

### PUT `/api/v1/mahasiswa/{id_mahasiswa}`

Menggunakan field yang sama dengan request POST. Seluruh field utama dikirim kembali dalam request PUT.

### POST `/api/v1/kelas/{id_kelas}/pertemuan/{id_pertemuan}/presensi/batch`

```json
{
  "items": [
    {"id_peserta_kelas": 1, "status_kehadiran": "Hadir"},
    {"id_peserta_kelas": 2, "status_kehadiran": "Izin", "keterangan": "Izin dengan keterangan"},
    {"id_peserta_kelas": 3, "status_kehadiran": "Hadir"}
  ]
}
```

## D. Status HTTP yang direncanakan/digunakan

| Status | Arti | Contoh kondisi |
|---:|---|---|
| 200 | OK | Data berhasil dibaca atau diubah. |
| 201 | Created | Data mahasiswa atau batch presensi berhasil dibuat. |
| 404 | Not Found | ID mahasiswa, kelas, atau pertemuan tidak ditemukan. |
| 409 | Conflict | NIM/email duplikat, presensi duplikat, atau penghapusan ditolak oleh relasi FK. |
| 422 | Unprocessable Entity | Format/validasi request tidak sesuai atau peserta bukan anggota aktif kelas. |
| 503 | Service Unavailable | Database tidak dapat dihubungi pada health check. |

## E. Aturan transaksi endpoint presensi batch

1. API memeriksa bahwa `id_pertemuan` memang milik `id_kelas` pada URL.
2. API memeriksa bahwa semua `id_peserta_kelas` adalah peserta aktif di kelas tersebut.
3. API menolak ID peserta yang berulang dalam satu request.
4. API menjalankan seluruh INSERT dalam satu transaksi.
5. Jika semua INSERT berhasil, transaksi di-`COMMIT`.
6. Jika terjadi kesalahan/duplikasi, transaksi di-`ROLLBACK` dan API mengembalikan respons konflik atau validasi.

## F. Catatan

Endpoint CRUD lima operasi di atas sudah memenuhi jumlah minimum lima endpoint CRUD. Endpoint tambahan disediakan agar fungsi API wajib berupa rekap presensi dan nilai, serta proses transaksi batch dapat didemonstrasikan. Dokumentasi interaktif otomatis tersedia melalui `/docs` setelah server FastAPI dijalankan.
