import json
import requests

BASE = "http://127.0.0.1:8000"

def main():
    with open("app/tests/test_cases.json", "r", encoding="utf-8") as f:
        cases = json.load(f)

    for c in cases:
        print("\n" + "=" * 80)
        print("CASE:", c["name"])
        r = requests.post(f"{BASE}/incoming_message", json={"sender": c["sender"], "message": c["message"]}, timeout=120)
        r.raise_for_status()
        data = r.json()
        print("needs_human:", data.get("needs_human"))
        print("score:", data.get("score"))
        print("\nFINAL RESPONSE:\n", data.get("final_response"))

if __name__ == "__main__":
    main()