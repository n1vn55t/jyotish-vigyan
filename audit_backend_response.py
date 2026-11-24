import urllib.request, json

req = urllib.request.Request(
    'http://127.0.0.1:8000/api/chart',
    data=json.dumps({
        "name": "Audit User",
        "birth_date": "1992-08-20",
        "birth_time": "09:15",
        "location": "Jaipur, Rajasthan",
        "latitude": 26.9124,
        "longitude": 75.7873,
        "utc_offset": 5.5
    }).encode('utf-8'),
    headers={'Content-Type': 'application/json'}
)

with urllib.request.urlopen(req) as resp:
    data = json.loads(resp.read().decode('utf-8'))

print("Top-level keys in response:")
for k in data.keys():
    v = data[k]
    if isinstance(v, dict):
        print(f"  {k}: dict with {len(v)} keys ({list(v.keys())[:5]}...)")
    elif isinstance(v, list):
        print(f"  {k}: list with {len(v)} items")
    else:
        print(f"  {k}: {type(v).__name__}")
