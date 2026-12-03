# SnipLink — URL Shortener

A fast, full-stack URL shortener built with **FastAPI**, **MySQL**, and a clean **HTML/CSS/JS** dashboard.

## Architecture

![Architecture Diagram](./arc.png?v=2)

## Features

- **Custom Short Codes** — Choose your own slug (e.g. `localhost:8000/github`) with length, character, reserved-route, and uniqueness validation, or auto-generate a 7-character random code.
- **URL Expiration** — Set an optional expiration timestamp (`expires_at`); expired links automatically return `410 Gone`.
- **Click & Usage Analytics** — Tracks total clicks, creation timestamps, last accessed time, daily activity (`GROUP BY DATE(created_at)`), and top-performing links.
- **API Key Authentication** — Protects link creation (`POST /shorten`) and deletion (`DELETE /urls/{short_code}`) via `X-API-Key`.
- **Web Dashboard & CLI Client** — Built-in responsive frontend at `/` plus a Python CLI client in `client/client.py`.

## Tech Stack

- **Backend:** FastAPI, Pydantic v2, Uvicorn
- **Database:** MySQL (`mysql-connector-python`)
- **Frontend:** Vanilla HTML, CSS, JavaScript
- **Client:** Python `requests`

## Project Structure

```text
url-shortner/
├── backend/
│   ├── auth.py        # X-API-Key verification
│   ├── database.py    # MySQL connection & schema migration
│   ├── main.py        # FastAPI app, static mount & lifespan
│   ├── routes.py      # API & redirect endpoints
│   ├── schema.py      # Pydantic models & validators
│   └── utils.py       # Cryptographic short code generator
├── frontend/
│   ├── index.html     # Dashboard UI
│   ├── styles.css     # Styling
│   └── app.js         # API integration & state
├── client/
│   └── client.py      # Python CLI client
├── arc.png            # Architecture diagram
└── requirements.txt
```

## Quick Start

### 1. Clone & Install

```bash
git clone https://github.com/dhyeysavalia01/url-shortener.git
cd url-shortener
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure Environment

Create a `.env` file in the project root:

```env
DB_HOST=localhost
DB_USER=root
DB_PASSWORD=your_mysql_password
DB_NAME=url_shortner
API_KEY=your_secret_api_key
```

Make sure the MySQL database (`url_shortner`) exists with a `urls` table:

```sql
CREATE TABLE IF NOT EXISTS urls (
    id INT AUTO_INCREMENT PRIMARY KEY,
    original_url TEXT NOT NULL,
    short_code VARCHAR(20) NOT NULL UNIQUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    clicks INT DEFAULT 0,
    expires_at DATETIME NULL DEFAULT NULL,
    last_accessed_at DATETIME NULL DEFAULT NULL
);
```

### 3. Run the Server

```bash
uvicorn backend.main:app --reload
```

- **Web Dashboard:** `http://127.0.0.1:8000`
- **API Docs (Swagger):** `http://127.0.0.1:8000/docs`
- **Health Check:** `http://127.0.0.1:8000/health`

## API Endpoints

| Method | Endpoint | Auth | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/shorten` | `X-API-Key` | Create a shortened URL (optional `custom_code`, `expires_at`) |
| `GET` | `/{short_code}` | Public | Redirect to original URL (`307`), or `410` if expired |
| `GET` | `/urls` | Public | List all shortened URLs |
| `GET` | `/urls/{short_code}` | Public | Get metadata & stats for a single short code |
| `GET` | `/analytics` | Public | Summary metrics, daily activity, and top links |
| `DELETE` | `/urls/{short_code}` | `X-API-Key` | Delete a shortened URL |
