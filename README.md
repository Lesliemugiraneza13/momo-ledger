# MoMo Ledger

A secure REST API for MTN MoMo SMS transactions, built in plain Python.

We take a phone's MoMo SMS backup (`modified_sms_v2.xml`), turn each message into a clean transaction, keep them in memory, and serve them over HTTP with full CRUD and Basic Authentication. No frameworks: just Python's own `http.server`.

**Group C** · Enterprise Web Development

## How it works

```
modified_sms_v2.xml
        │
        ▼
 dsa/xml_parser.py ─────────► logs/unprocessed_sms.log   (OTPs, failed, reversals)
        │
        ▼
 data/processed/transactions.json
        │
        ▼
 api/handlers.py   list + dictionary in memory, CRUD functions
        │
        ▼
 api/server.py     http.server on localhost:8000
        │
 api/auth.py       Basic Auth on every request (401 if wrong)
```

## Project structure

```
momo-ledger/
├── README.md
├── .gitignore
├── data/
│   ├── raw/                    modified_sms_v2.xml (kept local, not committed)
│   └── processed/
│       └── transactions.json   clean transactions from the parser
├── logs/
│   └── unprocessed_sms.log     SMS that are not transactions, with the reason
├── dsa/
│   ├── xml_parser.py           XML -> clean JSON
│   └── search_benchmark.py     linear search vs dictionary lookup
├── api/
│   ├── handlers.py             in-memory store and CRUD functions
│   ├── server.py               HTTP server and routing
│   └── auth.py                 Basic Authentication
├── docs/
│   └── api_docs.md             endpoint docs, security notes, benchmark results
└── screenshots/                curl / Postman test results
```

## Requirements

- **Python 3.9 or newer.** Nothing to install: we only use the standard library (`xml.etree.ElementTree`, `re`, `json`, `http.server`, `base64`).
- **curl or Postman** to test the API.

## How to run it

```
git clone <repo-url>
cd momo-ledger
```

Put `modified_sms_v2.xml` (from the course page) in `data/raw/`. It isn't in the repo because it contains real names and phone numbers.

On Windows, use `py` instead of `python` if `python` opens the Microsoft Store.

### 1. Parse the SMS

```
python dsa/xml_parser.py
```

Reads all 1,691 SMS, saves **1,648 transactions** to `data/processed/transactions.json`, and logs the other **43** (one-time passwords, failed transactions, reversals) to `logs/unprocessed_sms.log` with the reason.

### 2. Start the API

```
python api/server.py
```

The server runs on **http://localhost:8000**.

### 3. Try it

```
curl -u USERNAME:PASSWORD http://localhost:8000/transactions
curl -u wrong:login http://localhost:8000/transactions
```

The first returns every transaction. The second returns `401 Unauthorized`. The username and password are set in `api/auth.py`.

## Transaction format

```json
{
  "id": 1,
  "transaction_id": "76662021700",
  "transaction_type": "TRANSFER_IN",
  "amount": 2000.0,
  "fee": 0.0,
  "balance": 2000.0,
  "sender": "Jane Smith",
  "receiver": "Account Owner",
  "timestamp": "2024-05-10 16:30:51"
}
```

| Field | Notes |
|---|---|
| id | Our own number, used in `/transactions/{id}` |
| transaction_id | The TxId printed in the SMS. Null for transfers and deposits, which don't print one |
| transaction_type | TRANSFER_IN, TRANSFER_OUT, PAYMENT, BANK_DEPOSIT, UTILITY_OR_AIRTIME or WITHDRAWAL |
| amount, fee, balance | Numbers in RWF, commas and "RWF" removed |
| sender, receiver | "Account Owner" is the person whose phone the SMS came from |
| timestamp | `YYYY-MM-DD HH:MM:SS` |

## Endpoints

Every request needs Basic Authentication.

| Method | Endpoint | What it does | Success |
|---|---|---|---|
| GET | `/transactions` | List all transactions | 200 |
| GET | `/transactions/{id}` | Get one transaction | 200 |
| POST | `/transactions` | Add a transaction (JSON body) | 201 |
| PUT | `/transactions/{id}` | Update a transaction (JSON body) | 200 |
| DELETE | `/transactions/{id}` | Delete a transaction | 200 |

| Error | When |
|---|---|
| 400 Bad Request | Missing or invalid fields in the JSON body |
| 401 Unauthorized | Missing or wrong login |
| 404 Not Found | No transaction with that id |

Full request and response examples are in [docs/api_docs.md](docs/api_docs.md).

### Examples

```
# one transaction
curl -u USERNAME:PASSWORD http://localhost:8000/transactions/1

# add one
curl -u USERNAME:PASSWORD -X POST http://localhost:8000/transactions -H "Content-Type: application/json" -d "{\"transaction_type\": \"PAYMENT\", \"amount\": 500, \"fee\": 0, \"sender\": \"Account Owner\", \"receiver\": \"Shop\", \"timestamp\": \"2024-06-01 10:00:00\"}"

# update it
curl -u USERNAME:PASSWORD -X PUT http://localhost:8000/transactions/1 -H "Content-Type: application/json" -d "{\"amount\": 2500}"

# delete it
curl -u USERNAME:PASSWORD -X DELETE http://localhost:8000/transactions/1
```

## Security

Basic Authentication is enough for this project, but weak for a real product: the username and password are only Base64-encoded (anyone can decode them) and are sent with every request. A real API should use HTTPS with **JWT** tokens or **OAuth2**. Our full notes are in the security section of `docs/api_docs.md`.

## Search benchmark

```
python dsa/search_benchmark.py
```

Finds transactions by id two ways and times them:

- **Linear search** checks the list one by one: O(n). Time grows with the number of records.
- **Dictionary lookup** jumps straight to the id by its key: O(1) on average. Time stays flat.

On our 1,648 transactions, the dictionary was hundreds of times faster for records near the end of the list. Our results and the reasons are in `docs/api_docs.md`.

## Team

| Member | Role | Files |
|---|---|---|
| Leslie Mugiraneza | SMS parsing and cleaning | `dsa/xml_parser.py` |
| Bright Angel Kalungi | In-memory storage and CRUD | `api/handlers.py` |
| Thierry Muhire | Server, routing and README | `api/server.py` |
| Deborah Russell-Abia | Authentication and security notes | `api/auth.py` |
| Ansong Fortunate | Benchmark, endpoint testing and API docs | `dsa/search_benchmark.py`, `docs/api_docs.md` |

## Participation and attendance

Our full task tracker and meeting log: [BSE Team Task Sheet - EWD - Group C (formative 2)](https://docs.google.com/spreadsheets/d/1TGTMG28czYMfNdYBlXSzCme1B3rQ-xr5xZU26ODA-rI/edit?usp=sharing)

We ran this alongside the MoMo Database assignment, meeting on Mondays, Wednesdays and Thursdays.

| Date | Agenda | Facilitator | Attendance |
|---|---|---|---|
| Thu 03/12/2026 | Kick-off: REST API brief and role split | Bright Angel Kalungi | 4 of 5 (Deborah absent) |
| Mon 07/12/2026 | Shared JSON contract and parser plan | Thierry Muhire | 4 of 5 (Deborah absent) |
| Wed 09/12/2026 | Server, routing and authentication design | Ansong Fortunate | All 5 |
| Thu 10/12/2026 | Progress check | Leslie Mugiraneza | All 5 |
| Mon 14/12/2026 | Integration and testing | Deborah Russell-Abia | All 5 |
