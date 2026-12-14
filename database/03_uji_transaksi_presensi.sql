-- ============================================================
-- UJI TRANSAKSI INPUT PRESENSI - PJBL KELOMPOK 4
-- Prasyarat: jalankan 01_schema_dan_data.sql terlebih dahulu.
-- Jalankan tiap bagian secara terpisah agar hasil uji mudah dibuktikan.
-- Semua tabel menggunakan InnoDB.
-- ============================================================

-- ------------------------------------------------------------
-- A. UJI BERHASIL (COMMIT)
-- Jalankan bagian A satu kali. Pertemuan 2 kelas 1 masih kosong
-- pada data dummy awal.
-- ------------------------------------------------------------
START TRANSACTION;

INSERT INTO presensi
    (id_peserta_kelas, id_pertemuan, id_kelas, status_kehadiran, keterangan)
VALUES
    (1, 2, 1, 'Hadir', NULL);

INSERT INTO presensi
    (id_peserta_kelas, id_pertemuan, id_kelas, status_kehadiran, keterangan)
VALUES
    (2, 2, 1, 'Hadir', NULL);

COMMIT;

-- Verifikasi: hasil di bawah seharusnya menampilkan dua baris.
SELECT id_peserta_kelas, id_pertemuan, id_kelas, status_kehadiran
FROM presensi
WHERE id_pertemuan = 2 AND id_kelas = 1
ORDER BY id_peserta_kelas;

-- ------------------------------------------------------------
-- B. UJI GAGAL (ROLLBACK)
-- Jalankan perintah satu per satu.
-- Baris INSERT pertama valid, sedangkan INSERT kedua sengaja
-- duplikat karena peserta 1 sudah tercatat pada pertemuan 2.
-- Setelah INSERT kedua menghasilkan duplicate-key error,
-- segera jalankan ROLLBACK sebagai perintah terpisah.
-- ------------------------------------------------------------
-- START TRANSACTION;
-- INSERT INTO presensi
--     (id_peserta_kelas, id_pertemuan, id_kelas, status_kehadiran, keterangan)
-- VALUES (3, 2, 1, 'Izin', 'Data uji yang harus dibatalkan');
-- INSERT INTO presensi
--     (id_peserta_kelas, id_pertemuan, id_kelas, status_kehadiran, keterangan)
-- VALUES (1, 2, 1, 'Hadir', NULL); -- sengaja duplikat
-- ROLLBACK;

-- Verifikasi setelah ROLLBACK: hasil harus 0 baris untuk peserta 3.
-- SELECT COUNT(*) AS jumlah_data_yang_tersisa
-- FROM presensi
-- WHERE id_peserta_kelas = 3 AND id_pertemuan = 2 AND id_kelas = 1;
