-- ============================================================
-- USER MYSQL KHUSUS APLIKASI - PJBL KELOMPOK 4
-- Jalankan setelah database db_presensi_nilai dibuat.
-- Jalankan menggunakan akun administrator MySQL (misalnya root).
-- Ganti teks password contoh sebelum menjalankan perintah.
-- ============================================================

CREATE USER IF NOT EXISTS 'presensi_app'@'127.0.0.1'
IDENTIFIED BY 'GANTI_DENGAN_PASSWORD_KUAT';

-- Hak minimum yang dibutuhkan endpoint aplikasi:
-- SELECT untuk membaca; INSERT untuk menambah;
-- UPDATE untuk mengubah; DELETE untuk menghapus data mahasiswa.
GRANT SELECT, INSERT, UPDATE, DELETE
ON db_presensi_nilai.*
TO 'presensi_app'@'127.0.0.1';

-- Verifikasi hak akses user aplikasi.
SHOW GRANTS FOR 'presensi_app'@'127.0.0.1';

-- Catatan:
-- 1. Isi DB_USER dan DB_PASSWORD pada file .env sesuai akun di atas.
-- 2. Jika user sudah pernah dibuat dan password ingin diganti, jalankan:
-- ALTER USER 'presensi_app'@'127.0.0.1' IDENTIFIED BY 'PASSWORD_BARU';
-- 3. Jangan memberikan hak ALL PRIVILEGES kepada user aplikasi.
