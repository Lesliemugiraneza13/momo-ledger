# MoMo Transactions REST API Documentation

## Authentication & API Security

### How Authentication Works

All endpoints on the MoMo Transactions API are protected using **HTTP Basic Authentication** (`api/auth.py`). Every incoming HTTP request must include an `Authorization` header formatted as:

    Authorization: Basic <base64(username:password)>

#### Example Credential Encoding

Using the default test account `admin:momo_secure_2026`:

1. Combine username and password with a colon: `admin:momo_secure_2026`
2. Base64-encode the string: `YWRtaW46bW9tb19zZWN1cmVfMjAyNg==`
3. Attach the header to the request:

   Authorization: Basic YWRtaW46bW9tb19zZWN1cmVfMjAyNg==

#### Unauthorized Responses (`401`)

If the `Authorization` header is missing, uses a scheme other than `Basic`, contains corrupted Base64, or supplies invalid credentials, the server blocks the request before any CRUD logic executes and returns:

- **Status Code:** `401 Unauthorized`
- **Header:** `WWW-Authenticate: Basic realm="MoMo Transactions API"`
- **Body:**

```json
{
  "status": "error",
  "code": 401,
  "message": "Invalid username or password"
}

```



---

## API Endpoints Reference

* **Base URL:** `http://127.0.0.1:8000`
* **Content-Type:** `application/json`

### 1. Get All Transactions
* **Endpoint:** `GET /transactions`
* **Description:** Retrieves all parsed transactions in sequential order.
* **Sample Request:**
  ```bash
  curl -i -u admin:momo_secure_2026 -X GET http://127.0.0
  ```
* **Success Response (`200 OK`):**
  ```json
  [
    {
      "id": 1,
      "tx_id": "76662021700",
      "tx_type": "TRANSFER_IN",
      "amount": 2000.0,
      "fee": 0.0,
      "balance": 2000.0,
      "party_name": "Jane Smith (*********013)",
      "tx_date": "2024-05-10 16:30:51",
      "raw_body": "You have received 2000 RWF from Jane Smith..."
    }
  ]
  ```

### 2. Get Single Transaction by ID
* **Endpoint:** `GET /transactions/{id}`
* **Description:** Retrieves a single transaction record by its integer `id` using an O(1) dictionary lookup.
* **Sample Request:**
  ```bash
  curl -i -u admin:momo_secure_2026 -X GET http://127.0.0
  ```
* **Success Response (`200 OK`):**
  ```json
  {
    "id": 1,
    "tx_id": "76662021700",
    "tx_type": "TRANSFER_IN",
    "amount": 2000.0,
    "fee": 0.0,
    "balance": 2000.0,
    "party_name": "Jane Smith (*********013)",
    "tx_date": "2024-05-10 16:30:51",
    "raw_body": "You have received 2000 RWF from Jane Smith..."
  }
  ```
* **Error Responses:**
  * `400 Bad Request`: `{"error": "id must be a whole number"}`
  * `404 Not Found`: `{"error": "Transaction not found"}`

### 3. Create a New Transaction
* **Endpoint:** `POST /transactions`
* **Description:** Validates required fields (`tx_type`, `amount`, `party_name`, `tx_date`), assigns the next sequential `id`, and stores the record in memory.
* **Sample Request:**
  ```bash
  curl.exe -i -u admin:momo_secure_2026 -X POST http://127.0.0 -H "Content-Type: application/json" -d "{\"tx_id\": \"76662021700\", \"tx_type\": \"TRANSFER_IN\", \"amount\": 2000.0, \"fee\": 0.0, \"balance\": 2000.0, \"party_name\": \"Jane Smith (*********013)\", \"tx_date\": \"2024-05-10 16:30:51\", \"raw_body\": \"Received 2000 RWF\"}"
  ```
* **Success Response (`201 Created`):**
  ```json
  {
    "id": 1649,
    "tx_id": "76662021700",
    "tx_type": "TRANSFER_IN",
    "amount": 2000.0,
    "fee": 0.0,
    "balance": 2000.0,
    "party_name": "Jane Smith (*********013)",
    "tx_date": "2024-05-10 16:30:51",
    "raw_body": "Received 2000 RWF"
  }
  ```
* **Error Response (`400 Bad Request`):** `{"error": "Missing field: tx_type"}`

### 4. Update an Existing Transaction
* **Endpoint:** `PUT /transactions/{id}`
* **Description:** Updates one or more valid fields on an existing transaction record.
* **Sample Request:**
  ```bash
  curl.exe -i -u admin:momo_secure_2026 -X PUT http://127.0.0 -H "Content-Type: application/json" -d "{\"amount\": 2500.0, \"fee\": 50.0}"
  ```
* **Success Response (`200 OK`):**
  ```json
  {
    "id": 1,
    "tx_id": "76662021700",
    "tx_type": "TRANSFER_IN",
    "amount": 2500.0,
    "fee": 50.0,
    "balance": 2000.0,
    "party_name": "Jane Smith (*********013)",
    "tx_date": "2024-05-10 16:30:51",
    "raw_body": "You have received 2000 RWF from Jane Smith..."
  }
  ```
* **Error Responses:** `400 Bad Request` (invalid field/value), `404 Not Found` (ID does not exist)

### 5. Delete a Transaction
* **Endpoint:** `DELETE /transactions/{id}`
* **Description:** Deletes a transaction record from both `transactions_list` and `transactions_dict`.
* **Sample Request:**
  ```bash
  curl -i -u admin:momo_secure_2026 -X DELETE http://127.0.0
  ```
* **Success Response (`201 Created`):**
  ```json
  {
    "message": "Transaction 1 deleted"
  }
  ```
* **Error Responses:** `400 Bad Request` (non-integer ID), `404 Not Found` (ID does not exist)

---

## HTTP Status & Error Codes Summary

| Status Code | Status Text | Description |
| :--- | :--- | :--- |
| `200` | OK | Successful `GET` or `PUT` request |
| `201` | Created | Successful `POST` creation or `DELETE` removal |
| `400` | Bad Request | Malformed JSON, non-integer `id`, unknown field, or missing required field |
| `401` | Unauthorized | Missing, malformed, or invalid Basic Auth credentials |
| `404` | Not Found | No transaction matches the requested `id` |

---

## DSA Search Benchmark Results

### Execution Output
```text
====================================================================
MOMO TRANSACTION SEARCH BENCHMARK (Total Dataset: 1648 records)
====================================================================
Test Scenario                    | Linear (us)  | Dict (us)  | Speedup
--------------------------------------------------------------------
20-Record Subset (20 searches)   |      12.16   |     2.39   |   5.1x
Full Dataset (25 random IDs)     |    1024.79   |     1.91   | 537.8x
Full Dataset Worst-Case (Last ID) |      68.43   |     0.21   | 332.5x
====================================================================
```

### Why Dictionary Lookup is Faster
* **Time Complexity ($O(1)$ vs. $O(n)$):** Linear search scans `transactions_list` sequentially from index `0` until it finds a matching `id`. Across all **1,648 records**, 25 random lookups took **1,024.79 µs** (and checking the final ID took **68.43 µs**) because execution time grows linearly with dataset size ($O(n)$).
* **Hash Table Architecture:** Python dictionaries (`dict`) use **hash tables** under the hood. Calling `tx_dict.get(target_id)` hashes the integer key and maps directly to its memory address in **$O(1)$ constant time**, completing the same 25 lookups in **1.91 µs** (**537.8x faster**) regardless of whether the dataset has 20 or 1,648 records.

### Alternative Data Structures & Algorithms to Improve Efficiency
1. **Binary Search on a Sorted List — $O(\log n)$ Time, Low Memory:**
   * Because transaction IDs are assigned sequentially (`1, 2, 3...`), `transactions_list` is already sorted by `id`. Using Python's `bisect` module (Binary Search) halves the search space on each comparison, reducing worst-case lookups from 1,648 steps down to $\lceil \log_2(1648) \rceil = 11$ steps ($O(\log n)$) without the extra memory overhead of storing a separate hash table.
2. **B-Tree / Relational Database Indexing (e.g., SQLite / PostgreSQL):**
   * Storing transactions in a database with a **B-Tree index** on `id` (and secondary indexes on `tx_date` or `tx_type`) provides fast $O(\log n)$ lookups, persistent storage across server restarts, and efficient **range queries** (such as filtering transactions by date window or minimum `amount`), which standard hash maps cannot perform directly.





## Test & Benchmark Screenshots

### API CRUD & Error Handling Tests
* **401 Unauthorized (Invalid Credentials):** ![401 Unauthorized](screenshots/01_401_unauthorized.png)
* **GET All Transactions (`200 OK`):** ![GET All](screenshots/02_get_all.png)
* **GET Single Transaction (`200 OK`):** ![GET By ID](screenshots/03_get_by_id.png)
* **POST Create Transaction (`201 Created`):** ![POST Create](screenshots/04_post_create.png)
* **PUT Update Transaction (`200 OK`):** ![PUT Update](screenshots/05_put_update.png)
* **DELETE Transaction (`201 Created`):** ![DELETE Remove](screenshots/06_delete.png)
* **GET Invalid ID (`404 Not Found`):** ![400 Bad Request](screenshots/07_400_bad_request.png)
* **Server Terminal Logs (CRUD Requests):** ![Server Logs](screenshots/08_server_crud_logs.png)

### DSA Benchmark Execution
* **Search Benchmark Terminal Output:** ![Search Benchmark](screenshots/09_search_benchmark.png)


