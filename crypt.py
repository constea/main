#!/usr/bin/env python3
"""Шифрование/дешифрование файла AES-256-GCM (ключ из пароля через PBKDF2-HMAC-SHA256)."""

import argparse
import getpass
import hashlib
import os
import sys
from pathlib import Path

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

MAGIC, SALT, NONCE, ITERATIONS = b"CRYPT1", 16, 12, 200_000
HEADER = len(MAGIC) + SALT + NONCE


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


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=("encrypt", "decrypt"), help="режим работы")
    p.add_argument("input", type=Path, help="входной файл")
    p.add_argument("-k", "--key", help="пароль (если не указан, будет запрошен)")
    p.add_argument("-o", "--output", type=Path, help="выходной файл (по умолчанию <input>.enc / .dec)")
    args = p.parse_args()

    password = args.key or getpass.getpass("Пароль: ")
    suffix = ".enc" if args.mode == "encrypt" else ".dec"
    out = args.output or args.input.with_name(args.input.name + suffix)
    func = encrypt if args.mode == "encrypt" else decrypt

    try:
        out.write_bytes(func(args.input.read_bytes(), password))
    except (OSError, ValueError) as e:
        sys.exit(f"[-] Ошибка: {e}")
    print(f"[+] {args.mode}: {args.input} -> {out}")


if __name__ == "__main__":
    main()
