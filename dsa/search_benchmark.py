"""
DSA Search Benchmark: Linear Search vs. Dictionary Lookup
Compares execution speed when retrieving MoMo transactions by integer ID.
"""

import json
import os
import random
import time

# Path relative to this script -> data/processed/transactions.json
DATA_PATH = os.path.join(
    os.path.dirname(__file__), "..", "data", "processed", "transactions.json"
)
ITERATIONS = 1000  # Repeat lookups for reliable microsecond timing


def load_dataset(filepath=DATA_PATH):
    """Load parsed transactions and assign sequential integer IDs (1..N)."""
    with open(filepath, "r", encoding="utf-8") as file:
        records = json.load(file)

    transactions_list = []
    transactions_dict = {}

    for idx, record in enumerate(records, start=1):
        record["id"] = idx
        transactions_list.append(record)
        transactions_dict[idx] = record

    return transactions_list, transactions_dict


def linear_search(transactions, target_id):
    """O(n): Scan sequentially through the list of transaction dictionaries."""
    for tx in transactions:
        if tx["id"] == target_id:
            return tx
    return None


def dictionary_lookup(tx_dict, target_id):
    """O(1): Retrieve transaction directly by key from a hash map."""
    return tx_dict.get(target_id)


def benchmark_batch(transactions, tx_dict, target_ids):
    """Measure average execution time (in microseconds) across a batch of IDs."""
    # Time Linear Search
    start_linear = time.perf_counter()
    for _ in range(ITERATIONS):
        for tid in target_ids:
            linear_search(transactions, tid)
    linear_avg_us = ((time.perf_counter() - start_linear) / ITERATIONS) * 1_000_000

    # Time Dictionary Lookup
    start_dict = time.perf_counter()
    for _ in range(ITERATIONS):
        for tid in target_ids:
            dictionary_lookup(tx_dict, tid)
    dict_avg_us = ((time.perf_counter() - start_dict) / ITERATIONS) * 1_000_000

    return linear_avg_us, dict_avg_us


def main():
    transactions, tx_dict = load_dataset()
    total_records = len(transactions)

    if total_records < 20:
        print(f"Error: Found {total_records} records. At least 20 are required.")
        return

    print("=" * 68)
    print(f"MOMO TRANSACTION SEARCH BENCHMARK (Total Dataset: {total_records} records)")
    print("=" * 68)

    # Test 1: Benchmark 20 distinct records (subset of 20 records)
    subset_20 = transactions[:20]
    subset_20_dict = {tx["id"]: tx for tx in subset_20}
    ids_20 = [tx["id"] for tx in subset_20]
    lin_20, dict_20 = benchmark_batch(subset_20, subset_20_dict, ids_20)

    # Test 2: Benchmark 25 random records across the FULL dataset
    random.seed(42)  # Fixed seed for reproducible results
    sample_size = min(25, total_records)
    full_sample_ids = random.sample(range(1, total_records + 1), sample_size)
    lin_full, dict_full = benchmark_batch(transactions, tx_dict, full_sample_ids)

    # Test 3: Worst-case single lookup (last record in full dataset)
    last_id = [total_records]
    lin_worst, dict_worst = benchmark_batch(transactions, tx_dict, last_id)

    # Display Results Table
    print(f"{'Test Scenario':<32} | {'Linear (us)':<12} | {'Dict (us)':<10} | {'Speedup'}")
    print("-" * 68)
    print(f"{'20-Record Subset (20 searches)':<32} | {lin_20:>10.2f}   | {dict_20:>8.2f}   | {lin_20 / dict_20:>5.1f}x")
    print(f"{'Full Dataset (25 random IDs)':<32} | {lin_full:>10.2f}   | {dict_full:>8.2f}   | {lin_full / dict_full:>5.1f}x")
    print(f"{'Full Dataset Worst-Case (Last ID)':<32} | {lin_worst:>10.2f}   | {dict_worst:>8.2f}   | {lin_worst / dict_worst:>5.1f}x")
    print("=" * 68)


if __name__ == "__main__":
    main()

