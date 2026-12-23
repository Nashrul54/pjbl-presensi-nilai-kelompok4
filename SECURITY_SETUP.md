# Keamanan Dashboard Akademika – Kelompok 4

Pembaruan ini menambahkan autentikasi admin pada dashboard dan seluruh endpoint data.

## Fitur keamanan

- Login admin menggunakan hash password `scrypt` (password asli tidak disimpan di `.env`).
- Cookie sesi bertanda tangan, `HttpOnly`, `SameSite=Lax`, dan masa sesi 4 jam.
- Token CSRF diwajibkan pada request yang mengubah data (POST, PUT, DELETE), termasuk proses batch presensi.
- Pembatasan sederhana lima kegagalan login per alamat IP dalam jendela 15 menit (berlaku selama satu proses server berjalan).
- Header keamanan: `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`, dan Content Security Policy.
- Endpoint data serta `/docs` dan `/openapi.json` memerlukan sesi admin. Health check tetap tersedia tanpa login dan hanya mengembalikan status koneksi.
- Dashboard launcher mengikat server ke `127.0.0.1`, bukan semua antarmuka jaringan.

## Setup satu kali di Windows

1. Pastikan folder proyek sudah diperbarui dengan isi paket ini.
2. Buka CMD pada folder utama proyek.
3. Jalankan:

   ```cmd
   .venv\Scripts\activate
   pip install -r requirements.txt
   python setup_security.py
   ```

4. Buat username admin dan password unik minimal 12 karakter. Password tidak ditampilkan saat diketik. Script menambahkan `SESSION_SECRET`, `ADMIN_USERNAME`, `ADMIN_PASSWORD_HASH`, dan `COOKIE_SECURE=false` ke `.env` yang sudah ada tanpa menghapus pengaturan database.
5. Jalankan `run-dashboard.bat`.
6. Buka `http://127.0.0.1:8000/` dan login menggunakan akun yang baru dibuat.

## Penting

- Jangan unggah `.env` ke GitHub. Pastikan `.gitignore` mengecualikannya.
- Jangan membagikan password admin atau secret sesi.
- `COOKIE_SECURE=false` hanya untuk penggunaan lokal melalui HTTP. Bila dipasang pada HTTPS, ubah menjadi `COOKIE_SECURE=true` dan gunakan reverse proxy/hosting HTTPS yang benar.
- Pembatasan login ini bersifat in-memory dan ditujukan untuk demo lokal satu proses, bukan pengganti rate limiter terdistribusi.
- Untuk penggunaan internet/produksi, perlu hardening tambahan: HTTPS wajib, backup, logging/audit, manajemen akun multi-user/role, rate-limit di reverse proxy, dan pengelolaan secret terpisah.
- Health check publik tidak memberikan informasi detail konfigurasi. Database user aplikasi harus tetap memiliki hak minimum yang diperlukan, bukan hak administrator.

## Menguji API lewat Postman setelah login diaktifkan

1. Jalankan `GET {{baseUrl}}/api/v1/auth/csrf` dan salin nilai `csrf_token` dari response.
2. Jalankan `POST {{baseUrl}}/api/v1/auth/login` dengan header `X-CSRF-Token: <token-dari-langkah-1>` dan body JSON `{"username":"admin","password":"PASSWORD_ADMIN"}`. Gunakan password admin yang dibuat sendiri; jangan simpan password dalam collection yang dibagikan.
3. Postman menyimpan cookie sesi `akademika_session` untuk origin lokal. GET endpoint data dapat dijalankan setelah login.
4. Untuk POST/PUT/DELETE, sertakan header `X-CSRF-Token` dengan token baru yang dikembalikan response login.
5. `POST /api/v1/auth/logout` juga memerlukan header CSRF.

Untuk operasi sehari-hari, gunakan dashboard browser yang menangani cookie dan token CSRF secara otomatis.

### Postman dengan koleksi yang sudah diperbarui

- Impor `postman/PjBL_Kelompok4.postman_collection.json` versi terbaru.
- Impor `postman/PjBL_Kelompok4_Admin_Local.postman_environment.json`, lalu aktifkan environment tersebut.
- Isi `adminPassword` pada environment sebagai variable bertipe **Secret** dengan password admin lokal; jangan ekspor atau bagikan environment yang sudah berisi password.
- Jalankan `00 - Get CSRF Token`, kemudian `00b - Login Admin`.
- Setelah login, request GET/POST/PUT/DELETE di koleksi memakai cookie sesi dan token CSRF yang dikelola oleh collection script.
- `99 - Logout Admin` mengakhiri sesi.
