
import requests
import time
import random

API_URL = "http://localhost:8088/ingest/mt4"
API_KEY = "mt4_ingest_secret"
SYMBOLS = ["XAUUSD", "BTCUSD", "NAS100"]

headers = {
    "Authorization": f"Bearer {API_KEY}"
}

def generate_ticker(symbol):
    if symbol == "XAUUSD":
        price = 2300 + random.uniform(-10, 10)
    elif symbol == "BTCUSD":
        price = 65000 + random.uniform(-500, 500)
    else: # NAS100
        price = 18000 + random.uniform(-100, 100)
        
    return {
        "symbol": symbol,
        "bid": price - random.uniform(0.1, 0.5),
        "ask": price + random.uniform(0.1, 0.5),
        "ts": int(time.time()),
        "broker": "TMGM-Live"
    }

def main():
    print("Starting ingest verification script...")
    while True:
        for symbol in SYMBOLS:
            ticker = generate_ticker(symbol)
            try:
                response = requests.post(API_URL, json=ticker, headers=headers)
                if response.status_code == 200:
                    print(f"Successfully sent {symbol} data: {ticker}")
                else:
                    print(f"Error sending {symbol} data: {response.status_code} - {response.text}")
            except requests.exceptions.RequestException as e:
                print(f"Failed to connect to the backend: {e}")
        time.sleep(1)

if __name__ == "__main__":
    main()
