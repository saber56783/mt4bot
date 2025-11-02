
# MT4 Real-time Monitoring + WxPusher Notifications

This project provides a real-time monitoring solution for MetaTrader 4 (MT4), which sends notifications to WxPusher based on price fluctuations of specified symbols.

## Features

- **MT4 Expert Advisor (EA)**: Captures market data for specified symbols (XAUUSD, BTCUSD, NAS100) and sends it to a backend service.
- **Backend Service**: A Python-based backend built with FastAPI that processes the data, calculates price changes, and sends notifications.
- **WxPusher Integration**: Sends push notifications to your devices via WxPusher.
- **Dockerized**: The backend service is containerized using Docker for easy deployment.

## Project Structure

```
.
├── backend/
│   ├── app/
│   │   └── main.py
│   ├── Dockerfile
│   └── requirements.txt
├── mt4/
│   └── EA/
│       └── AlertBridge.mq4
├── scripts/
│   ├── run_dev.sh
│   ├── run_prod.sh
│   └── verify_ingest.py
├── .env.example
├── docker-compose.yml
└── README.md
```

## Getting Started

### Prerequisites

- [Docker Desktop](https://www.docker.com/products/docker-desktop) for Windows or Linux.
- An MT4 trading terminal (e.g., TMGM-Live).
- A WxPusher account to get your `appToken` and `UID`.

### WxPusher Setup

1. Go to the [WxPusher website](https://wxpusher.zjiecode.com/) and create an account.
2. Create a new application to get your `appToken`.
3. Follow the instructions to get your `UID` by subscribing to the application's QR code.

### Backend Deployment

1. **Clone the repository.**

2. **Configure environment variables:**
   - Create a `.env` file by copying the `.env.example` file:
     ```bash
     cp .env.example .env
     ```
   - Edit the `.env` file and fill in your WxPusher `appToken` and `UIDs`.

3. **Run the backend service:**
   - For production:
     ```bash
     chmod +x scripts/run_prod.sh
     ./scripts/run_prod.sh
     ```
   - For development:
     ```bash
     chmod +x scripts/run_dev.sh
     ./scripts/run_dev.sh
     ```

4. **Verify the backend:**
   - The backend service will be available at `http://localhost:8088`.
   - You can check its health at `http://localhost:8088/healthz`.

### MT4 EA Setup

1. **Install the EA:**
   - Open your MT4 terminal.
   - Go to `File > Open Data Folder`.
   - Navigate to the `MQL4/Experts` directory.
   - Copy the `AlertBridge.mq4` file into this directory.

2. **Compile the EA:**
   - Restart MT4 or refresh the Experts list in the Navigator panel.
   - Double-click on `AlertBridge` to open it in MetaEditor.
   - Click `Compile` in MetaEditor.

3. **Configure and run the EA:**
   - Drag the `AlertBridge` EA onto any chart.
   - In the `Inputs` tab, configure the following parameters:
     - `InpBackendUrl`: The URL of your backend service (e.g., `http://<your-host-ip>:8088/ingest/mt4`).
     - `InpApiKey`: The API key configured in your `.env` file.
     - `InpSendInterval`: The interval in seconds to send data.
     - `InpSymbols`: A comma-separated list of symbols to monitor.
   - Enable `Allow WebRequest for listed URL` in the `Common` tab and add your backend URL.
   - Click `OK` to start the EA.

### Local Testing

You can use the `verify_ingest.py` script to simulate data from the MT4 EA and test the backend.

```bash
python3 scripts/verify_ingest.py
```

This script will send simulated ticker data to the backend, which should trigger notifications if the price changes exceed the configured thresholds.

## Troubleshooting

- **EA not sending data**: Check the `Experts` tab in the MT4 terminal for any error messages. Ensure the backend URL is correct and accessible from the MT4 host.
- **No notifications**: Check the backend logs for errors. Verify that your WxPusher `appToken` and `UIDs` are correct.
