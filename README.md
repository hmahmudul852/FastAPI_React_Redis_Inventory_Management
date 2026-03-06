# FastAPI + React + Redis Inventory Management

An end-to-end mini inventory + ordering app: manage products in an Inventory API, place orders via a Payment API, and coordinate updates/refunds using Redis Streams—backed by Redis and served with a simple React UI.

Small demo project with:

- **Inventory service** (FastAPI + Redis OM): CRUD products
- **Payment service** (FastAPI + Redis OM): create orders, publish events
- **Redis Streams**: order-completed and refund events between services
- **React frontend**: product list/create + checkout UI

## Project structure

```
FastAPI_React_Redis_Inventory_Management/
  inventory/                 # FastAPI inventory service
  payment/                   # FastAPI payment service
  inventory-frontend/        # React (Create React App) frontend
  tests/                     # backend tests (pytest)
  requirements-dev.txt       # backend test deps
```

## Requirements

- **Python**: 3.9+ recommended
- **Node**: 16+ recommended (for CRA / `react-scripts`)
- **Redis**: local Redis or Redis Cloud instance

## Environment variables

Backend uses `.env` files (already created):

- `inventory/.env`
- `payment/.env`

These are **git-ignored**, so they’re safe to customize locally.

### Inventory (`inventory/.env`)

Key variables:

- `REDIS_HOST`, `REDIS_PORT`, `REDIS_PASSWORD`
- `CORS_ALLOW_ORIGINS` (comma-separated)
- `ORDER_COMPLETED_STREAM`, `REFUND_STREAM`

### Payment (`payment/.env`)

Key variables:

- `REDIS_HOST`, `REDIS_PORT`, `REDIS_PASSWORD`
- `INVENTORY_BASE_URL` (default `http://localhost:8000`)
- `ORDER_COMPLETED_STREAM`, `REFUND_STREAM`
- `ORDER_COMPLETE_DELAY_SECONDS` (simulated delay; tests set this to `0`)

### Frontend env

Create React App only exposes env vars prefixed with `REACT_APP_`.

- Copy `inventory-frontend/.env.example` → `inventory-frontend/.env` (optional)

Variables:

- `REACT_APP_INVENTORY_API_URL` (default `http://localhost:8000`)
- `REACT_APP_PAYMENT_API_URL` (default `http://localhost:8001`)

## Install

### Backend (Python deps)

From the project root:

```bash
python -m pip install -r inventory/requirements.txt -r payment/requirements.txt -r requirements-dev.txt
```

### Frontend (Node deps)

```bash
cd inventory-frontend
npm install
```

## Run (full stack)

### 1) Start Redis

Run Redis locally (example):

```bash
redis-server
```

Or use Redis Cloud and put the host/port/password into both `inventory/.env` and `payment/.env`.

### 2) Start backend APIs

Inventory API (port 8000):

```bash
cd inventory
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

Payment API (port 8001):

```bash
cd payment
python -m uvicorn main:app --host 127.0.0.1 --port 8001
```

### 3) (Optional) Start consumers

Inventory consumer (decrements stock, emits refunds):

```bash
cd inventory
python consumer.py
```

Payment consumer (marks refunded orders):

```bash
cd payment
python consumer.py
```

### 4) Start frontend (port 3000)

```bash
cd inventory-frontend
npm start
```

Open: `http://localhost:3000`

## Tests (backend)

Run backend tests from the project root:

```bash
python -m pytest
```
