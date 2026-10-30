import httpx

def client(url: str, payload: dict):
    with httpx.Client(timeout=180) as client:
        response = client.post(url, json=payload)

    response.raise_for_status()
    return response.json()


if __name__ == "__main__":
    url = "http://192.168.31.161:5000/playwright-scraper/api/generate-json"
    payload = {
        "bot_name": "chatgpt",
        "prompt": "Explain FastAPI"
    }
    result = client(url, payload)

    print(result)