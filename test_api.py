import requests

BASE = "http://127.0.0.1:8000"
login = requests.post(f"{BASE}/auth/login", json={"email": "master", "password": "alpha2026"})
print("LOGIN:", login.status_code, login.json())
token = login.json()["token"]
headers = {"Authorization": f"Bearer {token}"}
print("ME:", requests.get(f"{BASE}/me", headers=headers).json())
print("SIGNALS:", requests.get(f"{BASE}/signals", headers=headers).json()["signals"][0])
print("TRADE:", requests.post(f"{BASE}/paper-trades", headers=headers, json={"ticker": "NVDA"}).json())
print("PERFORMANCE:", requests.get(f"{BASE}/performance", headers=headers).json())
