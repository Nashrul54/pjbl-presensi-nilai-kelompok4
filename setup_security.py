"""Buat konfigurasi login admin Akademika tanpa menyimpan password teks biasa."""
from __future__ import annotations

import base64
import getpass
import hashlib
import secrets
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ENV_FILE = ROOT / ".env"


def make_password_hash(password: str) -> str:
    salt = secrets.token_bytes(16)
    n, r, p, dklen = 2**14, 8, 1, 64
    digest = hashlib.scrypt(
        password.encode("utf-8"), salt=salt, n=n, r=r, p=p,
        dklen=dklen, maxmem=64 * 1024 * 1024,
    )
    enc = lambda value: base64.b64encode(value).decode("ascii")
    return f"scrypt${n}${r}${p}${enc(salt)}${enc(digest)}"


def set_env_value(lines: list[str], key: str, value: str) -> list[str]:
    prefix = f"{key}="
    for index, line in enumerate(lines):
        if line.startswith(prefix):
            lines[index] = f"{key}={value}"
            return lines
    lines.append(f"{key}={value}")
    return lines


def main() -> None:
    if not ENV_FILE.exists():
        example = ROOT / ".env.example"
        if not example.exists():
            raise SystemExit("File .env.example tidak ditemukan. Buat .env terlebih dahulu.")
        ENV_FILE.write_text(example.read_text(encoding="utf-8"), encoding="utf-8")

    print("=== SETUP KEAMANAN DASHBOARD AKADEMIKA ===")
    print("Buat akun administrator lokal. Password minimal 12 karakter.")
    username = input("Nama pengguna admin [admin]: ").strip() or "admin"
    if len(username) > 80 or any(ch.isspace() for ch in username):
        raise SystemExit("Username maksimal 80 karakter dan tidak boleh mengandung spasi.")

    password = getpass.getpass("Password admin (tidak akan ditampilkan): ")
    confirm = getpass.getpass("Ulangi password admin: ")
    if len(password) < 12 or len(password) > 128:
        raise SystemExit("Password harus memiliki 12 sampai 128 karakter.")
    if password != confirm:
        raise SystemExit("Konfirmasi password tidak sama. Tidak ada perubahan yang disimpan.")

    lines = ENV_FILE.read_text(encoding="utf-8").splitlines()
    lines = set_env_value(lines, "SESSION_SECRET", secrets.token_urlsafe(48))
    lines = set_env_value(lines, "ADMIN_USERNAME", username)
    lines = set_env_value(lines, "ADMIN_PASSWORD_HASH", make_password_hash(password))
    lines = set_env_value(lines, "COOKIE_SECURE", "false")
    ENV_FILE.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")

    print("\nKonfigurasi keamanan berhasil disimpan ke .env.")
    print(f"Username admin: {username}")
    print("Password disimpan sebagai hash scrypt; password teks tidak ditulis ke file.")
    print("COOKIE_SECURE=false hanya untuk localhost HTTP. Jika dipasang pada HTTPS, ubah menjadi true.")
    print("Jangan kirim file .env ke GitHub atau kepada orang lain.")


if __name__ == "__main__":
    main()
