# Dashboard Akademika PRO — PjBL Kelompok 4

Dashboard web untuk Sistem Informasi Presensi dan Pengelolaan Nilai Mahasiswa. Frontend HTML/CSS/JavaScript disajikan oleh FastAPI dan mengambil data dari MySQL melalui REST API yang sama.

## Modul dashboard

1. **Dashboard:** ringkasan mahasiswa, kehadiran, dan nilai.
2. **Mahasiswa:** CRUD data mahasiswa.
3. **Mata Kuliah:** tambah, lihat, ubah, dan hapus mata kuliah.
4. **Kelas & Peserta:** buat/ubah/hapus kelas, daftarkan mahasiswa, serta ubah status peserta menjadi Aktif atau Mengundurkan Diri.
5. **Pertemuan:** menambahkan pertemuan per kelas dan melihat daftar sesi.
6. **Presensi:** memilih kelas dan pertemuan, memuat peserta yang belum memiliki catatan, mengisi status Hadir/Izin/Sakit/Alpa, lalu menyimpan seluruh batch dalam satu transaksi.
7. **Nilai:** melihat seluruh peserta aktif dan menyimpan nilai tugas, UTS, UAS, nilai akhir, serta huruf. Nilai akhir/huruf diisi mengikuti kebijakan dosen; dashboard tidak mengasumsikan bobot nilai.

## Pemasangan pada proyek yang sudah memiliki database

1. Backup folder proyek terlebih dahulu.
2. Hentikan server FastAPI dengan `Ctrl+C`.
3. Ekstrak paket update ke folder sementara.
4. Salin folder `app` dan `frontend` dari update ke folder proyek, izinkan file diganti.
5. Pertahankan file `.env` lokal yang sudah ada; jangan salin atau timpa `.env` dari perangkat lain.
6. Aktifkan virtual environment dan jalankan `pip install -r requirements.txt`.
7. Jika konfigurasi keamanan admin sudah ada, tidak perlu membuat akun lagi. Jika belum, jalankan `python setup_security.py`.
8. Jalankan `run-dashboard.bat`, lalu buka `http://127.0.0.1:8000/`.

## Keamanan

- Login admin berbasis hash password scrypt.
- Sesi admin dengan cookie HttpOnly/SameSite dan batas waktu.
- Endpoint data membutuhkan sesi autentikasi.
- Operasi POST/PUT/DELETE membutuhkan token CSRF.
- Header keamanan dan pembatasan percobaan login.
- Server lokal hanya bind ke `127.0.0.1`.
- `.env` tidak boleh diunggah ke GitHub.

## Catatan penggunaan

- Gunakan data dummy untuk demonstrasi kelas.
- Hapus mata kuliah/kelas dapat ditolak oleh foreign key bila sudah memiliki data terkait. Ini perilaku yang disengaja untuk menjaga integritas relasi.
- Presensi yang sudah tersimpan tidak ditampilkan lagi sebagai peserta yang belum dipresensi, sehingga mencegah input duplikat.
- Bobot nilai akhir belum ditentukan di database/rancangan tugas; isikan nilai akhir dan huruf sesuai ketentuan dosen.
- Paket ini telah diuji secara sintaks dan smoke test alur autentikasi/CSRF serta keberadaan rute API. Koneksi ke MySQL lokal tetap perlu diperiksa di komputer pengguna setelah pemasangan.
