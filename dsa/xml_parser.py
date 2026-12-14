# parser.py
# Reads the MoMo SMS backup (XML), finds the transactions in the text,
# cleans them and saves them as JSON. SMS that are not transactions go to a log file.
#
# How to run (from the main project folder):
#     python etl/parser.py

import xml.etree.ElementTree as ET
import re
import json
import os
from datetime import datetime

XML_FILE = "data/raw/modified_sms_v2.xml"
JSON_FILE = "data/processed/transactions.json"
LOG_FILE = "logs/unprocessed_sms.log"


# ---------------------------------------------------------------
# Small helper functions
# ---------------------------------------------------------------

def find(pattern, text):
    """Search the text with a regex and return the first group it captures, or None."""
    match = re.search(pattern, text, re.IGNORECASE)
    if match:
        return match.group(1).strip()
    return None


def clean_number(text):
    """Turn '1,000' or '1000 RWF' into the number 1000.0. Returns None if there is no number."""
    if text is None:
        return None
    text = text.replace(",", "").replace("RWF", "").strip()
    try:
        return float(text)
    except ValueError:
        return None


def clean_date(date_text, epoch_ms):
    """Return the date as 'YYYY-MM-DD HH:MM:SS'.
    Uses the date written in the SMS. If there is none, uses the phone's timestamp."""
    if date_text:
        return date_text  # the SMS already writes it as YYYY-MM-DD HH:MM:SS
    if epoch_ms:
        seconds = int(epoch_ms) / 1000
        return datetime.fromtimestamp(seconds).strftime("%Y-%m-%d %H:%M:%S")
    return None


# ---------------------------------------------------------------
# Read one SMS
# ---------------------------------------------------------------

def parse_sms(body, epoch_ms):
    """Returns (transaction, None) if the SMS is a transaction,
    or (None, reason) if it is not."""

    text = body.lower()

    # Step 1: skip messages that are not transactions
    if "one-time password" in text:
        return None, "Not a transaction (one-time password)"
    if "reversal has been initiated" in text:
        return None, "Reversal notice"
    if "failed at" in text:
        return None, "Failed transaction"

    # Step 2: find the type, the amount and the other person
    amount = None
    party = None

    if "you have received" in text:
        tx_type = "Incoming Money"
        match = re.search(r"received ([\d,]+) RWF from (.+?) \(", body)
        if match:
            amount = match.group(1)
            party = match.group(2)

    elif "bank deposit of" in text:
        tx_type = "Bank Deposit"
        amount = find(r"deposit of ([\d,]+) RWF", body)
        party = "Bank Deposit"

    elif "transferred to" in text:
        tx_type = "Transfer to Mobile Number"
        match = re.search(r"([\d,]+) RWF transferred to (.+?) \(", body)
        if match:
            amount = match.group(1)
            party = match.group(2)

    elif "via agent" in text and "withdrawn" in text:
        tx_type = "Withdrawal from Agent"
        match = re.search(r"via agent:\s*(.+?) \(.*?withdrawn ([\d,]+) RWF", body)
        if match:
            party = match.group(1)
            amount = match.group(2)

    elif "a transaction of" in text and "on your momo account" in text:
        tx_type = "Third Party Transaction"
        match = re.search(r"transaction of ([\d,]+) RWF by (.+?)\s+on your MOMO account", body)
        if match:
            amount = match.group(1)
            party = match.group(2)

    elif "your payment of" in text:
        match = re.search(r"payment of ([\d,]+) RWF to (.+?)(?:\s+\d+)?\s+(?:with token|has been completed)", body)
        if match:
            amount = match.group(1)
            party = match.group(2)
        # the receiver's name tells us what kind of payment it is
        name = (party or "").lower()
        if "airtime" in name:
            tx_type = "Airtime"
        elif "bundle" in name or "pack" in name:
            tx_type = "Internet and Voice Bundles"
        elif "cash power" in name:
            tx_type = "Cash Power"
        else:
            tx_type = "Payment to Code Holder"

    else:
        return None, "Unknown format"

    amount = clean_number(amount)
    if amount is None:
        return None, "Could not read the amount (" + tx_type + ")"

    # Step 3: fields that most SMS share
    tx_id = find(r"(?:TxId:?\s*|Financial Transaction Id:\s*)(\d+)", body)
    fee = clean_number(find(r"Fee (?:was|paid):?\s*([\d,]+)", body))
    balance = clean_number(find(r"new balance\s*:?\s*([\d,]+)", body))
    date_text = find(r"at (\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})", body)

    if fee is None:
        fee = 0.0
    balance = balance if balance is not None else 0.0

    # Step 4: build the clean record with the team's field names
    transaction = {
        "tx_id": tx_id,
        "tx_type": tx_type,
        "amount": amount,
        "fee": fee,
        "balance": balance,
        "party_name": party.strip() if party else None,
        "tx_date": clean_date(date_text, epoch_ms),
        "raw_body": body,
    }
    return transaction, None


# ---------------------------------------------------------------
# Read the whole file
# ---------------------------------------------------------------

def main():
    if not os.path.exists(XML_FILE):
        print("XML file not found:", XML_FILE)
        return

    tree = ET.parse(XML_FILE)
    root = tree.getroot()
    all_sms = root.findall("sms")

    transactions = []
    skipped = []

    number = 0
    for sms in all_sms:
        number = number + 1
        body = sms.get("body", "").strip()
        epoch_ms = sms.get("date")

        try:
            transaction, reason = parse_sms(body, epoch_ms)
        except Exception as error:
            # one bad SMS must never stop the whole script
            transaction = None
            reason = "Parser error: " + str(error)

        if transaction:
            transactions.append(transaction)
        else:
            skipped.append((number, reason, body))

    # save the clean transactions
    os.makedirs("data/processed", exist_ok=True)
    with open(JSON_FILE, "w", encoding="utf-8") as f:
        json.dump(transactions, f, indent=2, ensure_ascii=False)

    # save the skipped SMS with the reason
    os.makedirs("logs", exist_ok=True)
    with open(LOG_FILE, "w", encoding="utf-8") as f:
        f.write("Unprocessed SMS: " + str(len(skipped)) + " of " + str(len(all_sms)) + "\n\n")
        for number, reason, body in skipped:
            f.write("[SMS #" + str(number) + "] " + reason + "\n")
            f.write(body + "\n\n")

    # print a short summary
    print("SMS read:          ", len(all_sms))
    print("Transactions saved:", len(transactions), "->", JSON_FILE)
    print("SMS skipped:       ", len(skipped), "->", LOG_FILE)
    print()

    counts = {}
    for t in transactions:
        counts[t["tx_type"]] = counts.get(t["tx_type"], 0) + 1
    for tx_type in counts:
        print("  ", tx_type, ":", counts[tx_type])


if __name__ == "__main__":
    main()