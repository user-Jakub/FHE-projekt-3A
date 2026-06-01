"""Run off-chain FHE computations over encrypted transaction amounts."""

from __future__ import annotations

import base64
from collections import defaultdict

import tenseal as ts

from utils import (
    ENCRYPTED_TRANSACTIONS_FILE,
    FHE_RESULT_FILE,
    SECRET_CONTEXT_FILE,
    deterministic_result_id,
    ensure_directories,
    load_json,
    load_transactions,
    save_json,
    sha256_bytes,
)

FEE_RATE = 0.025
RISK_WEIGHT = 1.10


def _load_context() -> ts.Context:
    if not SECRET_CONTEXT_FILE.exists():
        raise FileNotFoundError(
            f"Missing {SECRET_CONTEXT_FILE}. Run python python/encrypt_transactions.py first."
        )
    return ts.context_from(SECRET_CONTEXT_FILE.read_bytes())


def _load_encrypted_vectors(context: ts.Context) -> list[dict[str, object]]:
    if not ENCRYPTED_TRANSACTIONS_FILE.exists():
        raise FileNotFoundError(
            f"Missing {ENCRYPTED_TRANSACTIONS_FILE}. Run python python/encrypt_transactions.py first."
        )
    encrypted_records = load_json(ENCRYPTED_TRANSACTIONS_FILE)
    vectors = []
    for record in encrypted_records:
        raw = base64.b64decode(record["ciphertext_base64"])
        vector = ts.ckks_vector_from(context, raw)
        vectors.append({**record, "vector": vector})
    return vectors


def _encrypted_sum(vectors: list[ts.CKKSVector]) -> ts.CKKSVector:
    if not vectors:
        raise ValueError("No encrypted vectors supplied")
    total = vectors[0].copy()
    for vector in vectors[1:]:
        total += vector
    return total


def compute() -> None:
    ensure_directories()
    context = _load_context()
    encrypted_records = _load_encrypted_vectors(context)
    plaintext_transactions = load_transactions()

    encrypted_amounts = [record["vector"] for record in encrypted_records]
    encrypted_total = _encrypted_sum(encrypted_amounts)
    encrypted_fee_total = encrypted_total * FEE_RATE
    encrypted_risk_weighted_total = encrypted_total * RISK_WEIGHT

    grouped_by_sender: dict[str, list[ts.CKKSVector]] = defaultdict(list)
    for record in encrypted_records:
        grouped_by_sender[str(record["sender"])].append(record["vector"])
    encrypted_sender_totals = {
        sender: _encrypted_sum(vectors) for sender, vectors in grouped_by_sender.items()
    }

    # Small encrypted-by-encrypted multiplication demo: square the first amount.
    # CKKS multiplication is approximate and consumes multiplicative depth.
    encrypted_square_demo = encrypted_amounts[0] * encrypted_amounts[0]

    plaintext_total = encrypted_total.decrypt()[0]
    plaintext_fee_total = encrypted_fee_total.decrypt()[0]
    plaintext_risk_weighted_total = encrypted_risk_weighted_total.decrypt()[0]
    sender_totals = {
        sender: vector.decrypt()[0] for sender, vector in encrypted_sender_totals.items()
    }
    square_demo = encrypted_square_demo.decrypt()[0]

    serialized_total = encrypted_total.serialize()
    result_hash = sha256_bytes(serialized_total)
    result_id = deterministic_result_id("encrypted-total-v1", result_hash)

    expected_total = sum(float(tx["amount"]) for tx in plaintext_transactions)
    output = {
        "result_id": result_id,
        "result_hash": result_hash,
        "plaintext_total": plaintext_total,
        "plaintext_total_scaled_cents": int(round(plaintext_total * 100)),
        "expected_plaintext_total": expected_total,
        "fee_rate": FEE_RATE,
        "plaintext_fee_total": plaintext_fee_total,
        "risk_weight": RISK_WEIGHT,
        "plaintext_risk_weighted_total": plaintext_risk_weighted_total,
        "sender_totals": sender_totals,
        "encrypted_total_size_bytes": len(serialized_total),
        "encrypted_square_demo_first_amount": square_demo,
        "expected_square_demo_first_amount": float(plaintext_transactions[0]["amount"]) ** 2,
    }
    save_json(FHE_RESULT_FILE, output)

    print("Completed off-chain encrypted computation.")
    print(f"Encrypted sum decrypted for demo validation: {plaintext_total:.4f}")
    print(f"Expected plaintext sum: {expected_total:.4f}")
    print(f"Encrypted fee total at {FEE_RATE:.2%}: {plaintext_fee_total:.4f}")
    print("Grouped encrypted totals by sender:")
    for sender, value in sorted(sender_totals.items()):
        print(f"  {sender}: {value:.4f}")
    print(f"SHA-256 commitment to encrypted total: {result_hash}")
    print(f"Result file: {FHE_RESULT_FILE}")


if __name__ == "__main__":
    compute()
