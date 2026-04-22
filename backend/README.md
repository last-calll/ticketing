# Ticketing System Backend

A lightweight FastAPI backend designed to manage driver tickets.

## Quick Start

Follow these steps to get the server up and running on your local machine.

### 1. Prerequisites

Ensure you have [uv](https://docs.astral.sh/uv/) installed.

### 2. Setup and Installation

Navigate to the project root and sync the environment. `uv` will automatically create a virtual environment and install the dependencies listed in `pyproject.toml`.

```bash
uv sync
```

### 3. Running the Server

You can run the backend directly using `uv run`. This ensures the script executes within the context of your project's virtual environment.

```bash
uv run python src/main.py
```

The server will start at `http://localhost:8000`.

## API Endpoints

Once the server is running, you can interact with the following endpoints:

| Method   | Endpoint         | Description                               |
|----------|------------------|-------------------------------------------|
| **GET**  | `/tickets`       | Retrieve all logged tickets.              |
| **POST** | `/create-ticket` | Submit a new ticket (JSON body required). |

### Interactive Documentation

FastAPI automatically generates interactive Swagger UI documentation. View it here: **[http://localhost:8000/docs](http://localhost:8000/docs)**.

## Telegram API

To update the webhook, open <https://api.telegram.org/botTELEGRAM_TOKEN/setWebhook?url=WEBHOOK_URL> where `TELEGRAM_TOKEN` is taken from the `.env` file, and `WEBHOOK_URL` is a url to the FastAPI backend webhook (e.g., `example.com/webhook`).

## Example Usage

### Create a Ticket

You can use `curl` or any API client (like Postman/Insomnia) to test the POST endpoint:

```bash
curl -X POST "http://localhost:8000/create-ticket" \
     -H "Content-Type: application/json" \
     -d '{
           "driver_name": "Lewis Hamilton",
           "vehicle_id": "W15",
           "issue": "Engine overheating"
         }'

```

### CORS Configuration

The backend is currently configured to allow requests from `http://localhost:5173` (default Vite port). To change this, update the `origins` list in `src/main.py`.
