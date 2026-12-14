# In-memory storage and CRUD logic for the MoMo transactions.
# Every function returns (status_code, data) so server.py can send it straight back.

import json
import os

# Leslie's parser saves the clean transactions here (path is relative to this file)
JSON_FILE = os.path.join(os.path.dirname(__file__), "..", "data", "processed", "transactions.json")

transactions_list = []   # all transactions, in order
transactions_dict = {}   # the same transactions, keyed by id for fast lookup
next_id = 1              # the id the next new transaction will get

# Field names come from Leslie's parser output (plus "id", which we add)
TEXT_FIELDS = ["tx_id", "tx_type", "party_name", "tx_date", "raw_body"]
NUMBER_FIELDS = ["amount", "fee", "balance"]
REQUIRED_FIELDS = ["tx_type", "amount", "party_name", "tx_date"]


def load_data(records):
    """Fill the list and the dictionary with the parsed transactions.
    The parser's records have no id, so we number them 1, 2, 3... in order."""
    global next_id
    transactions_list.clear()
    transactions_dict.clear()
    number = 1
    for record in records:
        record["id"] = number
        transactions_list.append(record)
        transactions_dict[number] = record
        number = number + 1
    next_id = number


def load_from_file(path=JSON_FILE):
    """Read the parser's JSON file and load it."""
    with open(path, encoding="utf-8") as f:
        load_data(json.load(f))


def to_int(value):
    """Turn '5' into 5. Return None if it is not a whole number."""
    try:
        return int(value)
    except (ValueError, TypeError):
        return None


def validate(data, require_all):
    """Return an error message if the data is bad, or None if it is fine."""
    if not isinstance(data, dict) or (not data and not require_all):
        return "Body must be a JSON object with at least one field"
    for key in data:
        if key not in TEXT_FIELDS + NUMBER_FIELDS:
            return "Unknown field: " + key
    if require_all:
        for field in REQUIRED_FIELDS:
            if field not in data:
                return "Missing field: " + field
    for field in TEXT_FIELDS:
        # tx_id may be null: some SMS have no transaction id
        if field in data and data[field] is None and field == "tx_id":
            continue
        if field in data and not isinstance(data[field], str):
            return field + " must be text"
    for field in NUMBER_FIELDS:
        if field in data:
            value = data[field]
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                return field + " must be a number"
    return None


def get_all():
    return 200, transactions_list


def get_by_id(id):
    id = to_int(id)
    if id is None:
        return 400, {"error": "id must be a whole number"}
    record = transactions_dict.get(id)
    if record is None:
        return 404, {"error": "Transaction not found"}
    return 200, record


def create(data):
    global next_id
    error = validate(data, require_all=True)
    if error:
        return 400, {"error": error}

    record = {
        "id": next_id,
        "tx_id": data.get("tx_id"),
        "tx_type": data["tx_type"],
        "amount": float(data["amount"]),
        "fee": float(data.get("fee", 0)),
        "balance": float(data.get("balance", 0)),
        "party_name": data["party_name"],
        "tx_date": data["tx_date"],
        "raw_body": data.get("raw_body", ""),
    }
    next_id += 1
    transactions_list.append(record)
    transactions_dict[record["id"]] = record
    return 201, record


def update(id, data):
    status, record = get_by_id(id)
    if status != 200:
        return status, record          # 400 or 404 from get_by_id
    error = validate(data, require_all=False)
    if error:
        return 400, {"error": error}

    for key, value in data.items():
        if key in NUMBER_FIELDS:
            value = float(value)
        record[key] = value            # list and dict share this record
    return 200, record


def delete(id):
    status, record = get_by_id(id)
    if status != 200:
        return status, record
    transactions_list.remove(record)
    del transactions_dict[record["id"]]
    return 200, {"message": "Transaction " + str(record["id"]) + " deleted"}
