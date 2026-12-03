#!/usr/bin/env python3
"""Шифрование/дешифрование файла AES-256-GCM (ключ из пароля через PBKDF2-HMAC-SHA256). Диалоговый режим."""

import getpass
import hashlib
import os
import sys
from pathlib import Path

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

MAGIC, SALT, NONCE, ITERATIONS = b"CRYPT1", 16, 12, 200_000
HEADER = len(MAGIC) + SALT + NONCE
ATTEMPTS = 3


def derive_key(password: str, salt: bytes) -> bytes:
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt, ITERATIONS, 32)


def encrypt(data: bytes, password: str) -> bytes:
    salt, nonce = os.urandom(SALT), os.urandom(NONCE)
    return MAGIC + salt + nonce + AESGCM(derive_key(password, salt)).encrypt(nonce, data, None)


def decrypt(data: bytes, password: str) -> bytes:
    if not data.startswith(MAGIC):
        raise ValueError("неверный формат файла (нет маркера CRYPT1)")
    salt = data[len(MAGIC):len(MAGIC) + SALT]
    nonce = data[len(MAGIC) + SALT:HEADER]
    try:
        return AESGCM(derive_key(password, salt)).decrypt(nonce, data[HEADER:], None)
    except InvalidTag:
        raise ValueError("неверный ключ или повреждённый файл") from None


def ask(prompt: str, check=None, default: str = "") -> str:
    """Спрашивает, пока check не вернёт None. Пустой ввод даёт default. Кавычки по краям убираются."""
    hint = f" [{default}]" if default else ""
    while True:
        value = input(f"{prompt}{hint}: ").strip().strip("\"'") or default
        error = check(value) if check else None
        if error is None:
            return value
        print(f"[-] {error}")


def ask_password(confirm: bool) -> str:
    while True:
        password = getpass.getpass("Пароль: ")
        if not password:
            print("[-] Пароль не может быть пустым")
        elif not confirm or getpass.getpass("Повторите пароль: ") == password:
            return password
        else:
            print("[-] Пароли не совпадают")


def main() -> None:
    print("Шифрование файла AES-256-GCM (Ctrl+C для выхода)\n")
    encrypting = ask("Режим: 1 - зашифровать, 2 - расшифровать",
                     lambda v: None if v in ("1", "2") else "введите 1 или 2") == "1"

    src = Path(ask("Входной файл",
                   lambda v: None if Path(v).expanduser().is_file() else "файл не найден")).expanduser()
    data = src.read_bytes()
    if not encrypting and not data.startswith(MAGIC):
        sys.exit("[-] Ошибка: неверный формат файла (нет маркера CRYPT1)")

    default_out = str(src.with_name(src.name + (".enc" if encrypting else ".dec")))
    out = Path(ask("Выходной файл",
                   lambda v: "совпадает с входным файлом" if Path(v).expanduser().resolve() == src.resolve() else None,
                   default_out)).expanduser()
    if out.exists() and ask(f"{out} уже существует, перезаписать? (y/n)",
                            lambda v: None if v.lower() in ("y", "n") else "введите y или n").lower() != "y":
        sys.exit("Отменено")

    if encrypting:
        result = encrypt(data, ask_password(confirm=True))
    else:
        for _ in range(ATTEMPTS):
            try:
                result = decrypt(data, ask_password(confirm=False))
                break
            except ValueError as e:
                print(f"[-] {e}")
        else:
            sys.exit("[-] Слишком много неудачных попыток")

    out.write_bytes(result)
    print(f"[+] Готово: {src} -> {out}")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        sys.exit("\nОтменено")
    except OSError as e:
        sys.exit(f"[-] Ошибка: {e}")
