import json, urllib.request

payload = {
    "name": "Test User",
    "birth_date": "1990-05-15",
    "birth_time": "14:30",
    "location": "New Delhi",
    "latitude": 28.6139,
    "longitude": 77.2090,
    "utc_offset": 5.5
}

req = urllib.request.Request(
    "http://127.0.0.1:8000/api/chart",
    data=json.dumps(payload).encode("utf-8"),
    headers={"Content-Type": "application/json"}
)

try:
    with urllib.request.urlopen(req) as resp:
        data = json.loads(resp.read().decode())
        print("Status code:", resp.status)
        print("Chart keys:", list(data.keys()))
        yr = data.get("varshphal_kundali", {}).get("year_rulership", {})
        print("Year rulership King:", yr.get("king"), "Minister:", yr.get("minister"))
        print("Hindi King Guidance:", yr.get("localized_guidance", {}).get("hi", {}).get("king"))
        print("Hindi Minister Guidance:", yr.get("localized_guidance", {}).get("hi", {}).get("minister"))
except Exception as e:
    print("Error:", e)
