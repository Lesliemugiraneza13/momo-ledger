# search_comparison.py
# Finds a transaction by its id in two ways and compares how fast each one is.
#
#   Linear search:     check the list one record at a time.        O(n)
#   Dictionary lookup: jump straight to the record by its id key.  O(1)
#
# How to run (from the main project folder, after parser.py):
#     python dsa/search_comparison.py

import json
import time

JSON_FILE = "data/processed/transactions.json"
REPEATS = 1000  # each search runs 1000 times so the time is big enough to measure


def linear_search(transactions, target_id):
    """Look at each transaction in order until the id matches."""
    for t in transactions:
        if t["id"] == target_id:
            return t
    return None


def dictionary_lookup(index, target_id):
    """Go straight to the transaction with this id."""
    return index.get(target_id)


def measure(search, data, target_id):
    """Run one search many times and return the average time in microseconds."""
    start = time.perf_counter()
    for i in range(REPEATS):
        search(data, target_id)
    end = time.perf_counter()
    return (end - start) / REPEATS * 1000000


def main():
    # 1. load the transactions and give each one an id: 1, 2, 3...
    with open(JSON_FILE, encoding="utf-8") as f:
        transactions = json.load(f)

    number = 1
    for t in transactions:
        t["id"] = number
        number = number + 1

    total = len(transactions)
    print("Transactions:", total)
    if total < 20:
        print("The brief needs at least 20. Run the parser on the full XML first.")
        return

    # 2. build the dictionary once: id -> transaction
    index = {}
    for t in transactions:
        index[t["id"]] = t

    # 3. compare the two searches on a few ids
    tests = [
        ("first id", 1),
        ("middle id", total // 2),
        ("last id", total),
        ("missing id", total + 1),
    ]

    print()
    print("Case          Linear (us)   Dictionary (us)")
    for name, target_id in tests:
        linear_time = measure(linear_search, transactions, target_id)
        dict_time = measure(dictionary_lookup, index, target_id)
        print(f"{name:<12}  {linear_time:>10.3f}    {dict_time:>10.3f}")

    # 4. watch how the time grows as the list gets bigger (searching for the last id)
    print()
    print("Records       Linear (us)   Dictionary (us)")
    for size in [20, 100, 500, 1000, total]:
        if size > total:
            continue
        part = transactions[:size]
        part_index = {}
        for t in part:
            part_index[t["id"]] = t
        linear_time = measure(linear_search, part, size)
        dict_time = measure(dictionary_lookup, part_index, size)
        print(f"{size:<12}  {linear_time:>10.3f}    {dict_time:>10.3f}")


main()