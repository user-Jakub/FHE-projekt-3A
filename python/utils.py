"""Shared helpers for the FHE off-chain Ethereum educational demo."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any

import tenseal as ts
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[1]
PYTHON_DIR = PROJECT_ROOT / "python"
DATA_DIR = PYTHON_DIR / "data"
RESULTS_DIR = PROJECT_ROOT / "results"
ARTIFACTS_DIR = PROJECT_ROOT / "artifacts"

TRANSACTIONS_FILE = DATA_DIR / "transactions.json"
SECRET_CONTEXT_FILE = RESULTS_DIR / "ckks_secret_context.tenseal"
PUBLIC_CONTEXT_FILE = RESULTS_DIR / "ckks_public_context.tenseal"
ENCRYPTED_TRANSACTIONS_FILE = RESULTS_DIR / "encrypted_transactions.json"
FHE_RESULT_FILE = RESULTS_DIR / "fhe_result.json"
BENCHMARK_RESULTS_FILE = RESULTS_DIR / "benchmark_results.csv"
CONTRACT_ARTIFACT_FILE = ARTIFACTS_DIR / "contracts" / "FHEResultStorage.sol" / "FHEResultStorage.json"


def ensure_directories() -> None:
    """Create output directories used by the scripts."""
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    DATA_DIR.mkdir(parents=True, exist_ok=True)


def load_transactions(path: Path = TRANSACTIONS_FILE) -> list[dict[str, Any]]:
    """Load sample transaction data from JSON."""
    if not path.exists():
        raise FileNotFoundError(f"Transaction file not found: {path}")
    with path.open("r", encoding="utf-8") as file:
        transactions = json.load(file)
    if not isinstance(transactions, list):
        raise ValueError("transactions.json must contain a list of transactions")
    return transactions


def save_json(path: Path, data: Any) -> None:
    """Write JSON with stable formatting."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as file:
        json.dump(data, file, indent=2, sort_keys=True)
        file.write("\n")


def load_json(path: Path) -> Any:
    """Read a JSON file."""
    if not path.exists():
        raise FileNotFoundError(f"JSON file not found: {path}")
    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def create_ckks_context(
    poly_modulus_degree: int = 8192,
    coeff_mod_bit_sizes: list[int] | None = None,
    global_scale: float = 2**40,
) -> ts.Context:
    """Create a TenSEAL CKKS context suitable for local experimentation.

    CKKS supports approximate arithmetic over real numbers. The context includes
    Galois keys for vector operations and relinearization keys for multiplication.
    """
    if coeff_mod_bit_sizes is None:
        coeff_mod_bit_sizes = [60, 40, 40, 60]

    context = ts.context(
        ts.SCHEME_TYPE.CKKS,
        poly_modulus_degree=poly_modulus_degree,
        coeff_mod_bit_sizes=coeff_mod_bit_sizes,
    )
    context.global_scale = global_scale
    context.generate_galois_keys()
    context.generate_relin_keys()
    return context


def sha256_bytes(data: bytes) -> str:
    """Return a 0x-prefixed SHA-256 digest for bytes."""
    return "0x" + hashlib.sha256(data).hexdigest()


def deterministic_result_id(label: str, result_hash: str) -> str:
    """Build a bytes32-compatible deterministic result id."""
    payload = f"{label}:{result_hash}".encode("utf-8")
    return sha256_bytes(payload)


def require_env_vars(*names: str) -> dict[str, str]:
    """Load .env and fail clearly if required variables are missing."""
    load_dotenv(PROJECT_ROOT / ".env")
    values: dict[str, str] = {}
    missing: list[str] = []
    for name in names:
        value = os.getenv(name)
        if not value or value.startswith("replace_with_"):
            missing.append(name)
        else:
            values[name] = value
    if missing:
        joined = ", ".join(missing)
        raise EnvironmentError(
            f"Missing required environment variables: {joined}. "
            "Copy .env.example to .env and fill in the values."
        )
    return values
