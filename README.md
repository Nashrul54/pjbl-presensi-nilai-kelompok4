# Sistem Informasi Presensi dan Pengelolaan Nilai Mahasiswa

**Proyek PjBL Kelompok 4 – Basis Data Relasional, MySQL dan Python**  
**Kasus:** Presensi dan nilai kuliah (kasus nomor 4 pada materi dosen).

## 1. Deskripsi

Proyek ini mengelola data mahasiswa, mata kuliah, kelas, peserta kelas, pertemuan, presensi, dan nilai. Backend menggunakan Python FastAPI dan database MySQL. Data yang disertakan merupakan data dummy untuk demonstrasi, bukan data mahasiswa sebenarnya.

## 2. Struktur repository

```text
pjbl_kelompok4/
├── app/
│   ├── db.py
│   └── main.py
├── database/
│   ├── 01_schema_dan_data.sql
│   ├── 02_user_aplikasi.sql
│   └── 03_uji_transaksi_presensi.sql
├── docs/
│   ├── ERD_kelompok4.png
│   ├── ERD_kelompok4.svg
│   ├── ERD_kelompok4.dot
│   ├── DAFTAR_ENDPOINT.md
│   └── CHECKLIST_PERTEMUAN13.md
├── postman/
│   └── PjBL_Kelompok4.postman_collection.json
├── .env.example
├── .gitignore
├── README.md
└── requirements.txt
```

## 3. Persyaratan

- Python 3.10 atau lebih baru.
- MySQL 8.0.16 atau lebih baru (agar constraint `CHECK` ditegakkan).
- Git.
- Postman untuk pengujian HTTP.

## 4. Menyiapkan database dan user aplikasi

Jalankan MySQL, kemudian buka phpMyAdmin atau MySQL Workbench.

1. Jalankan `database/01_schema_dan_data.sql` menggunakan akun administrator MySQL. Skrip membuat database `db_presensi_nilai`, tujuh tabel, relasi, index, dan data dummy.
2. Buka `database/02_user_aplikasi.sql`. Ganti password contoh dengan password kuat milik kelompok, lalu jalankan menggunakan akun administrator MySQL.
3. Pastikan hasil `SHOW GRANTS` menunjukkan hak `SELECT`, `INSERT`, `UPDATE`, dan `DELETE` pada `db_presensi_nilai.*`.
4. Jangan menggunakan akun `root` untuk koneksi aplikasi. Aplikasi memakai user khusus `presensi_app`.

Tujuh tabel yang dibuat:

1. `mahasiswa`
2. `mata_kuliah`
3. `kelas`
4. `peserta_kelas`
5. `pertemuan`
6. `presensi`
7. `nilai`

Lihat `docs/ERD_kelompok4.png` untuk diagram relasi.

## 5. Menyiapkan koneksi `.env`

Salin `.env.example` menjadi `.env`, lalu isi `DB_PASSWORD` dengan password user `presensi_app` yang sama persis seperti saat menjalankan `CREATE USER`.

Windows Command Prompt:

```bat
copy .env.example .env
```

PowerShell:

```powershell
Copy-Item .env.example .env
```

File `.env` sudah dimasukkan ke `.gitignore`. Jangan commit atau mengirim file ini ke repository publik. File `.env.example` hanya berisi placeholder, bukan password asli.

## 6. Menyiapkan keamanan dashboard

Sebelum menjalankan dashboard pertama kali, siapkan akun admin lokal. Setelah `.env` database terisi, jalankan:

```bat
python setup_security.py
```

Masukkan username dan password admin sendiri (minimal 12 karakter). Password tidak ditampilkan saat diketik dan hanya hash `scrypt` yang disimpan ke `.env`. Script juga membuat `SESSION_SECRET` acak. Jangan unggah atau membagikan `.env`.

Dashboard dan endpoint data dilindungi sesi admin. Operasi POST/PUT/DELETE memerlukan token CSRF. Percobaan login dibatasi lima kegagalan per IP dalam 15 menit. Sesi berlaku maksimal empat jam.

## 7. Menjalankan API

Buka terminal di folder repository:

```bash
python -m venv .venv
```

Aktifkan virtual environment.

Windows Command Prompt:

```bat
.venv\Scripts\activate.bat
```

PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

Linux/macOS:

```bash
source .venv/bin/activate
```

Pasang dependensi dan jalankan server:

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Alamat lokal:

- API: http://127.0.0.1:8000
- Swagger UI: http://127.0.0.1:8000/docs
- OpenAPI JSON: http://127.0.0.1:8000/openapi.json
- Health check: http://127.0.0.1:8000/api/v1/health

Jika koneksi gagal, periksa service MySQL, port, nama database, dan isi `.env`.

## 8. Endpoint API

Lima endpoint CRUD minimum untuk entitas mahasiswa:

| Method | Endpoint | Fungsi |
|---|---|---|
| GET | `/api/v1/mahasiswa` | Menampilkan daftar mahasiswa |
| POST | `/api/v1/mahasiswa` | Menambahkan mahasiswa |
| GET | `/api/v1/mahasiswa/{id_mahasiswa}` | Menampilkan detail mahasiswa |
| PUT | `/api/v1/mahasiswa/{id_mahasiswa}` | Mengubah data mahasiswa |
| DELETE | `/api/v1/mahasiswa/{id_mahasiswa}` | Menghapus mahasiswa jika tidak memiliki relasi akademik |

Endpoint tambahan:

| Method | Endpoint | Fungsi |
|---|---|---|
| POST | `/api/v1/kelas/{id_kelas}/pertemuan/{id_pertemuan}/presensi/batch` | Input presensi batch dalam satu transaksi |
| GET | `/api/v1/kelas/{id_kelas}/presensi/rekap` | Rekap presensi per kelas |
| GET | `/api/v1/kelas/{id_kelas}/nilai` | Rekap nilai per kelas |
| GET | `/api/v1/health` | Memeriksa koneksi API dan database |

Detail request dan response terdapat pada `docs/DAFTAR_ENDPOINT.md`.

## 9. Pengujian Postman

Impor `postman/PjBL_Kelompok4.postman_collection.json` ke Postman. Impor juga `postman/PjBL_Kelompok4_Admin_Local.postman_environment.json`, aktifkan environment tersebut, dan isi `adminPassword` sebagai variable bertipe Secret. Jangan ekspor atau bagikan environment yang sudah berisi password.

Jalankan `00 - Get CSRF Token`, lalu `00b - Login Admin`. Setelah login, collection script menyertakan token CSRF pada request yang mengubah data. Cookie sesi disimpan oleh Postman untuk origin lokal. Gunakan `99 - Logout Admin` untuk mengakhiri sesi.

Collection berisi pengujian:

- GET daftar mahasiswa.
- POST mahasiswa baru.
- GET detail mahasiswa.
- PUT data mahasiswa.
- DELETE mahasiswa uji.
- POST transaksi presensi berhasil.
- POST transaksi presensi gagal karena duplikasi.

Untuk membuktikan rollback transaksi gagal, collection sengaja mengirim data peserta 3 lebih dahulu, lalu peserta 1 yang sudah tercatat pada pertemuan yang sama. API seharusnya mengembalikan HTTP 409 dan membatalkan seluruh batch. Verifikasi di MySQL:

```sql
SELECT COUNT(*) AS jumlah_data_yang_tersisa
FROM presensi
WHERE id_peserta_kelas = 3 AND id_pertemuan = 2 AND id_kelas = 1;
```

Hasil yang diharapkan setelah uji gagal adalah `0` untuk peserta 3 pada pertemuan 2, karena insert pertama ikut di-rollback. Jalankan uji transaksi berhasil terlebih dahulu dan jangan mengulanginya sebelum menghapus data uji atau menyiapkan ulang database.

Simpan screenshot Postman yang menunjukkan GET/POST berhasil, transaksi sukses, transaksi gagal (HTTP 409), dan hasil query verifikasi rollback untuk bukti lembar kerja.

## 10. Pengujian SQL transaksi manual

File `database/03_uji_transaksi_presensi.sql` memuat contoh COMMIT dan skenario ROLLBACK. Baca instruksi komentar dan jalankan bagian uji gagal per statement: setelah perintah INSERT duplikat menghasilkan error, jalankan `ROLLBACK` secara terpisah.

## 11. Git

Dari folder repository:

```bash
git init
git add .
git commit -m "PjBL Kelompok 4: database dan REST API"
git branch -M main
git remote add origin https://github.com/USERNAME/NAMA-REPOSITORY.git
git push -u origin main
```

Ganti URL remote dengan repository kelompok yang sebenarnya. Jangan menambahkan `.env`, password, atau data mahasiswa nyata.

## 12. Batasan proyek

- Data awal adalah data dummy.
- Rumus/bobot nilai akhir belum ditetapkan karena perlu mengikuti ketentuan dosen.
- Autentikasi yang tersedia saat ini adalah satu akun administrator lokal; belum ada manajemen multi-user atau role dosen/mahasiswa.
- Pembatasan login disimpan di memori satu proses dan akan reset ketika server dimulai ulang.
- Untuk deployment internet/produksi, diperlukan HTTPS, logging/audit, backup, manajemen role, rate limiting pada reverse proxy, dan pengelolaan secret yang sesuai.

## 13. Dashboard web (tampilan browser)

Proyek menyediakan dashboard web sederhana dengan CSS responsif. Dashboard mengambil data langsung dari REST API yang sama, sehingga data yang ditampilkan berasal dari database MySQL, bukan data contoh yang ditulis statis di halaman.

Setelah MySQL dan FastAPI aktif, jalankan:

```bash
uvicorn app.main:app --reload
```

Buka alamat berikut di browser:

- Dashboard: http://127.0.0.1:8000/
- Dokumentasi API: http://127.0.0.1:8000/docs

Fitur dashboard:

- Login admin, sesi berbatas waktu, logout, dan proteksi CSRF pada operasi perubahan data.
- Header keamanan browser dan perlindungan akses endpoint data.
- Ringkasan jumlah mahasiswa, presensi, dan rata-rata nilai.
- Daftar mahasiswa dengan pencarian.
- Tambah, ubah, dan hapus data mahasiswa melalui endpoint CRUD.
- Rekap presensi berdasarkan kelas.
- Rekap nilai berdasarkan kelas.
- Indikator status koneksi API dan database.

Dashboard menggunakan endpoint API pada origin yang sama dan file statis di folder `frontend/`. Jangan menjalankan `index.html` dengan klik dua kali; buka melalui FastAPI agar request API bekerja.

**Catatan keamanan:** implementasi login ini ditujukan untuk demonstrasi lokal kelas dan satu administrator. Jalankan pada `127.0.0.1`. Jangan mempublikasikan aplikasi ke internet atau jaringan umum tanpa HTTPS dan hardening deployment lebih lanjut.
