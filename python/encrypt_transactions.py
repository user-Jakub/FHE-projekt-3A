"""Encrypt sample transaction amounts with TenSEAL CKKS vectors."""

from __future__ import annotations

import base64
import time

import tenseal as ts

from utils import (
    ENCRYPTED_TRANSACTIONS_FILE,
    PUBLIC_CONTEXT_FILE,
    SECRET_CONTEXT_FILE,
    create_ckks_context,
    ensure_directories,
    load_transactions,
    save_json,
)


def encrypt_transactions() -> None:
    ensure_directories()
    transactions = load_transactions()
    context = create_ckks_context()

    encrypted_records = []
    start = time.perf_counter()
    for transaction in transactions:
        amount = float(transaction["amount"])
        encrypted_amount = ts.ckks_vector(context, [amount])
        serialized = encrypted_amount.serialize()
        encrypted_records.append(
            {
                "transaction_id": transaction["transaction_id"],
                "sender": transaction["sender"],
                "receiver": transaction["receiver"],
                "ciphertext_base64": base64.b64encode(serialized).decode("ascii"),
                "ciphertext_size_bytes": len(serialized),
            }
        )
    elapsed = time.perf_counter() - start

    SECRET_CONTEXT_FILE.write_bytes(context.serialize(save_secret_key=True))
    PUBLIC_CONTEXT_FILE.write_bytes(context.serialize(save_secret_key=False))
    save_json(ENCRYPTED_TRANSACTIONS_FILE, encrypted_records)

    print("Encrypted transaction amounts with TenSEAL CKKS.")
    print(f"Transactions encrypted: {len(encrypted_records)}")
    print(f"Encryption wall time: {elapsed:.4f} seconds")
    print(f"Encrypted data: {ENCRYPTED_TRANSACTIONS_FILE}")
    print(f"Secret context for local demo decryption: {SECRET_CONTEXT_FILE}")
    print(f"Public context for computation-only workflows: {PUBLIC_CONTEXT_FILE}")


if __name__ == "__main__":
    encrypt_transactions()
