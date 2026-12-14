-- ============================================================
-- PJBL KELOMPOK 4
-- Sistem Informasi Presensi dan Pengelolaan Nilai Mahasiswa
-- MySQL 8.0.16+ (InnoDB, utf8mb4)
--
-- Catatan:
-- 1. Jalankan pada database baru/kosong bernama db_presensi_nilai.
-- 2. Skrip ini TIDAK menghapus database atau tabel yang sudah ada.
-- 3. Data mahasiswa di bawah hanya data dummy untuk pengujian.
-- ============================================================

CREATE DATABASE IF NOT EXISTS db_presensi_nilai
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;
USE db_presensi_nilai;

-- 1. MAHASISWA
CREATE TABLE IF NOT EXISTS mahasiswa (
    id_mahasiswa INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    nim VARCHAR(20) NOT NULL,
    nama_lengkap VARCHAR(100) NOT NULL,
    email VARCHAR(100) NULL,
    program_studi VARCHAR(100) NOT NULL,
    angkatan YEAR NOT NULL,
    status_mahasiswa ENUM('Aktif', 'Cuti', 'Lulus') NOT NULL DEFAULT 'Aktif',
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT uq_mahasiswa_nim UNIQUE (nim),
    CONSTRAINT uq_mahasiswa_email UNIQUE (email)
) ENGINE=InnoDB;

-- 2. MATA KULIAH
CREATE TABLE IF NOT EXISTS mata_kuliah (
    id_mk INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    kode_mk VARCHAR(15) NOT NULL,
    nama_mk VARCHAR(100) NOT NULL,
    sks TINYINT UNSIGNED NOT NULL,
    semester_rekomendasi TINYINT UNSIGNED NULL,
    CONSTRAINT uq_mata_kuliah_kode UNIQUE (kode_mk),
    CONSTRAINT chk_mata_kuliah_sks CHECK (sks BETWEEN 1 AND 6),
    CONSTRAINT chk_mata_kuliah_semester CHECK (
        semester_rekomendasi IS NULL OR semester_rekomendasi BETWEEN 1 AND 14
    )
) ENGINE=InnoDB;

-- 3. KELAS YANG DIBUKA UNTUK SUATU MATA KULIAH
CREATE TABLE IF NOT EXISTS kelas (
    id_kelas INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    id_mk INT UNSIGNED NOT NULL,
    kode_kelas VARCHAR(10) NOT NULL,
    semester_akademik ENUM('Ganjil', 'Genap') NOT NULL,
    tahun_ajaran VARCHAR(9) NOT NULL,
    nama_dosen VARCHAR(100) NOT NULL,
    kapasitas SMALLINT UNSIGNED NOT NULL DEFAULT 40,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_kelas_penawaran UNIQUE (
        id_mk, kode_kelas, semester_akademik, tahun_ajaran
    ),
    CONSTRAINT fk_kelas_mata_kuliah
        FOREIGN KEY (id_mk) REFERENCES mata_kuliah (id_mk)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT chk_kelas_kapasitas CHECK (kapasitas > 0)
) ENGINE=InnoDB;

-- 4. PESERTA KELAS (tabel penghubung mahasiswa dan kelas)
CREATE TABLE IF NOT EXISTS peserta_kelas (
    id_peserta_kelas INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    id_kelas INT UNSIGNED NOT NULL,
    id_mahasiswa INT UNSIGNED NOT NULL,
    tanggal_daftar DATE NOT NULL DEFAULT (CURRENT_DATE),
    status_peserta ENUM('Aktif', 'Mengundurkan Diri') NOT NULL DEFAULT 'Aktif',
    CONSTRAINT uq_peserta_kelas_mahasiswa UNIQUE (id_kelas, id_mahasiswa),
    CONSTRAINT uq_peserta_kelas_id_kelas UNIQUE (id_peserta_kelas, id_kelas),
    CONSTRAINT fk_peserta_kelas_kelas
        FOREIGN KEY (id_kelas) REFERENCES kelas (id_kelas)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT fk_peserta_kelas_mahasiswa
        FOREIGN KEY (id_mahasiswa) REFERENCES mahasiswa (id_mahasiswa)
        ON UPDATE CASCADE ON DELETE RESTRICT
) ENGINE=InnoDB;

-- 5. PERTEMUAN PER KELAS
CREATE TABLE IF NOT EXISTS pertemuan (
    id_pertemuan INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    id_kelas INT UNSIGNED NOT NULL,
    pertemuan_ke TINYINT UNSIGNED NOT NULL,
    tanggal DATE NOT NULL,
    materi VARCHAR(150) NULL,
    CONSTRAINT uq_pertemuan_kelas_nomor UNIQUE (id_kelas, pertemuan_ke),
    CONSTRAINT uq_pertemuan_id_kelas UNIQUE (id_pertemuan, id_kelas),
    CONSTRAINT fk_pertemuan_kelas
        FOREIGN KEY (id_kelas) REFERENCES kelas (id_kelas)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT chk_pertemuan_nomor CHECK (pertemuan_ke >= 1)
) ENGINE=InnoDB;

-- 6. PRESENSI MAHASISWA PER PERTEMUAN
CREATE TABLE IF NOT EXISTS presensi (
    id_presensi INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    id_peserta_kelas INT UNSIGNED NOT NULL,
    id_pertemuan INT UNSIGNED NOT NULL,
    id_kelas INT UNSIGNED NOT NULL,
    status_kehadiran ENUM('Hadir', 'Izin', 'Sakit', 'Alpa') NOT NULL,
    waktu_input DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    keterangan VARCHAR(255) NULL,
    CONSTRAINT uq_presensi_peserta_pertemuan
        UNIQUE (id_peserta_kelas, id_pertemuan),
    CONSTRAINT fk_presensi_peserta_kelas
        FOREIGN KEY (id_peserta_kelas, id_kelas)
        REFERENCES peserta_kelas (id_peserta_kelas, id_kelas)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT fk_presensi_pertemuan_kelas
        FOREIGN KEY (id_pertemuan, id_kelas)
        REFERENCES pertemuan (id_pertemuan, id_kelas)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    INDEX idx_presensi_pertemuan (id_pertemuan),
    INDEX idx_presensi_status (status_kehadiran)
) ENGINE=InnoDB;

-- 7. NILAI MAHASISWA PER KELAS
CREATE TABLE IF NOT EXISTS nilai (
    id_nilai INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    id_peserta_kelas INT UNSIGNED NOT NULL,
    nilai_tugas DECIMAL(5,2) NULL,
    nilai_uts DECIMAL(5,2) NULL,
    nilai_uas DECIMAL(5,2) NULL,
    nilai_akhir DECIMAL(5,2) NULL,
    nilai_huruf VARCHAR(2) NULL,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT uq_nilai_peserta_kelas UNIQUE (id_peserta_kelas),
    CONSTRAINT fk_nilai_peserta_kelas
        FOREIGN KEY (id_peserta_kelas)
        REFERENCES peserta_kelas (id_peserta_kelas)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT chk_nilai_tugas CHECK (nilai_tugas IS NULL OR nilai_tugas BETWEEN 0 AND 100),
    CONSTRAINT chk_nilai_uts CHECK (nilai_uts IS NULL OR nilai_uts BETWEEN 0 AND 100),
    CONSTRAINT chk_nilai_uas CHECK (nilai_uas IS NULL OR nilai_uas BETWEEN 0 AND 100),
    CONSTRAINT chk_nilai_akhir CHECK (nilai_akhir IS NULL OR nilai_akhir BETWEEN 0 AND 100)
) ENGINE=InnoDB;

-- ============================================================
-- DATA DUMMY (BUKAN DATA MAHASISWA SEBENARNYA)
-- Insert dibuat agar dapat langsung digunakan untuk demo API.
-- ============================================================
INSERT INTO mahasiswa
    (id_mahasiswa, nim, nama_lengkap, email, program_studi, angkatan)
VALUES
    (1, 'DUMMY24001', 'Andi Pratama', 'andi.dummy@example.test', 'Teknik Informatika', 2024),
    (2, 'DUMMY24002', 'Budi Santoso', 'budi.dummy@example.test', 'Teknik Informatika', 2024),
    (3, 'DUMMY24003', 'Citra Lestari', 'citra.dummy@example.test', 'Teknik Informatika', 2024),
    (4, 'DUMMY24004', 'Dewi Anggraini', 'dewi.dummy@example.test', 'Teknik Informatika', 2024)
ON DUPLICATE KEY UPDATE
    nama_lengkap = VALUES(nama_lengkap),
    program_studi = VALUES(program_studi),
    angkatan = VALUES(angkatan);

INSERT INTO mata_kuliah
    (id_mk, kode_mk, nama_mk, sks, semester_rekomendasi)
VALUES
    (1, 'BD101', 'Basis Data Relasional', 3, 3),
    (2, 'IF102', 'Pemrograman Java', 3, 2)
ON DUPLICATE KEY UPDATE
    nama_mk = VALUES(nama_mk), sks = VALUES(sks),
    semester_rekomendasi = VALUES(semester_rekomendasi);

INSERT INTO kelas
    (id_kelas, id_mk, kode_kelas, semester_akademik, tahun_ajaran, nama_dosen, kapasitas)
VALUES
    (1, 1, 'A', 'Ganjil', '2026/2027', 'Dosen Contoh 1', 40),
    (2, 2, 'B', 'Ganjil', '2026/2027', 'Dosen Contoh 2', 35)
ON DUPLICATE KEY UPDATE
    nama_dosen = VALUES(nama_dosen), kapasitas = VALUES(kapasitas);

INSERT INTO peserta_kelas
    (id_peserta_kelas, id_kelas, id_mahasiswa, tanggal_daftar, status_peserta)
VALUES
    (1, 1, 1, '2026-08-20', 'Aktif'),
    (2, 1, 2, '2026-08-20', 'Aktif'),
    (3, 1, 3, '2026-08-20', 'Aktif'),
    (4, 2, 1, '2026-08-21', 'Aktif'),
    (5, 2, 4, '2026-08-21', 'Aktif')
ON DUPLICATE KEY UPDATE status_peserta = VALUES(status_peserta);

INSERT INTO pertemuan
    (id_pertemuan, id_kelas, pertemuan_ke, tanggal, materi)
VALUES
    (1, 1, 1, '2026-09-01', 'Pengenalan basis data'),
    (2, 1, 2, '2026-09-08', 'Model relasional'),
    (3, 2, 1, '2026-09-02', 'Pengenalan Java')
ON DUPLICATE KEY UPDATE tanggal = VALUES(tanggal), materi = VALUES(materi);

INSERT INTO presensi
    (id_presensi, id_peserta_kelas, id_pertemuan, id_kelas, status_kehadiran, keterangan)
VALUES
    (1, 1, 1, 1, 'Hadir', NULL),
    (2, 2, 1, 1, 'Izin', 'Contoh izin'),
    (3, 3, 1, 1, 'Hadir', NULL),
    (4, 4, 3, 2, 'Hadir', NULL),
    (5, 5, 3, 2, 'Sakit', 'Contoh sakit')
ON DUPLICATE KEY UPDATE
    status_kehadiran = VALUES(status_kehadiran), keterangan = VALUES(keterangan);

INSERT INTO nilai
    (id_nilai, id_peserta_kelas, nilai_tugas, nilai_uts, nilai_uas, nilai_akhir, nilai_huruf)
VALUES
    (1, 1, 85.00, 82.00, 88.00, 85.00, 'A'),
    (2, 2, 78.00, 80.00, 79.00, 79.00, 'B'),
    (3, 3, 90.00, 88.00, 92.00, 90.00, 'A'),
    (4, 4, 80.00, 82.00, 84.00, 82.00, 'A'),
    (5, 5, 75.00, 77.00, 73.00, 75.00, 'B')
ON DUPLICATE KEY UPDATE
    nilai_tugas = VALUES(nilai_tugas), nilai_uts = VALUES(nilai_uts),
    nilai_uas = VALUES(nilai_uas), nilai_akhir = VALUES(nilai_akhir),
    nilai_huruf = VALUES(nilai_huruf);

-- ============================================================
-- QUERY REKAP PRESENSI PER KELAS
-- ============================================================
-- Ganti parameter 1 dengan id_kelas yang akan direkap.
-- SELECT m.nim, m.nama_lengkap,
--        SUM(p.status_kehadiran = 'Hadir') AS hadir,
--        SUM(p.status_kehadiran = 'Izin') AS izin,
--        SUM(p.status_kehadiran = 'Sakit') AS sakit,
--        SUM(p.status_kehadiran = 'Alpa') AS alpa,
--        COUNT(p.id_presensi) AS total_catatan
-- FROM peserta_kelas pk
-- JOIN mahasiswa m ON m.id_mahasiswa = pk.id_mahasiswa
-- LEFT JOIN presensi p ON p.id_peserta_kelas = pk.id_peserta_kelas
-- WHERE pk.id_kelas = 1
-- GROUP BY m.id_mahasiswa, m.nim, m.nama_lengkap
-- ORDER BY m.nim;

-- ============================================================
-- QUERY REKAP NILAI PER KELAS
-- ============================================================
-- SELECT m.nim, m.nama_lengkap, n.nilai_tugas, n.nilai_uts,
--        n.nilai_uas, n.nilai_akhir, n.nilai_huruf
-- FROM nilai n
-- JOIN peserta_kelas pk ON pk.id_peserta_kelas = n.id_peserta_kelas
-- JOIN mahasiswa m ON m.id_mahasiswa = pk.id_mahasiswa
-- WHERE pk.id_kelas = 1
-- ORDER BY m.nim;
