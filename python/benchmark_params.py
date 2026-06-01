"""Benchmark CKKS parameter choices for the educational FHE demo."""

from __future__ import annotations

import csv
import time
from dataclasses import dataclass

import tenseal as ts

from utils import BENCHMARK_RESULTS_FILE, create_ckks_context, ensure_directories, load_transactions


@dataclass(frozen=True)
class BenchmarkConfig:
    name: str
    poly_modulus_degree: int
    coeff_mod_bit_sizes: list[int]
    global_scale: float


CONFIGS = [
    BenchmarkConfig("balanced_8192_scale_2_40", 8192, [60, 40, 40, 60], 2**40),
    BenchmarkConfig("faster_8192_scale_2_30", 8192, [50, 30, 30, 50], 2**30),
    BenchmarkConfig("larger_16384_scale_2_40", 16384, [60, 40, 40, 40, 60], 2**40),
]


def _elapsed(callable_obj):
    start = time.perf_counter()
    value = callable_obj()
    return value, time.perf_counter() - start


def run_benchmark() -> None:
    ensure_directories()
    amounts = [float(tx["amount"]) for tx in load_transactions()]
    rows = []

    for config in CONFIGS:
        print(f"Benchmarking {config.name}...")
        context, context_time = _elapsed(
            lambda: create_ckks_context(
                poly_modulus_degree=config.poly_modulus_degree,
                coeff_mod_bit_sizes=config.coeff_mod_bit_sizes,
                global_scale=config.global_scale,
            )
        )
        encrypted_vectors, encryption_time = _elapsed(
            lambda: [ts.ckks_vector(context, [amount]) for amount in amounts]
        )

        def add_all():
            total = encrypted_vectors[0]
            for vector in encrypted_vectors[1:]:
                total += vector
            return total

        encrypted_total, addition_time = _elapsed(add_all)
        encrypted_product, multiplication_time = _elapsed(lambda: encrypted_total * 0.025)
        _, decryption_time = _elapsed(lambda: encrypted_product.decrypt())
        ciphertext_size = len(encrypted_vectors[0].serialize())
        total_ciphertext_size = sum(len(vector.serialize()) for vector in encrypted_vectors)

        rows.append(
            {
                "config_name": config.name,
                "poly_modulus_degree": config.poly_modulus_degree,
                "coeff_mod_bit_sizes": "-".join(str(size) for size in config.coeff_mod_bit_sizes),
                "global_scale": int(config.global_scale),
                "context_creation_seconds": f"{context_time:.6f}",
                "encryption_seconds": f"{encryption_time:.6f}",
                "addition_seconds": f"{addition_time:.6f}",
                "multiplication_seconds": f"{multiplication_time:.6f}",
                "decryption_seconds": f"{decryption_time:.6f}",
                "single_ciphertext_size_bytes": ciphertext_size,
                "all_ciphertexts_size_bytes": total_ciphertext_size,
            }
        )

    with BENCHMARK_RESULTS_FILE.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    print(f"Benchmark results saved to {BENCHMARK_RESULTS_FILE}")


if __name__ == "__main__":
    run_benchmark()
