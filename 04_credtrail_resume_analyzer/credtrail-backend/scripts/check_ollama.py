import httpx

try:
    response = httpx.get('http://localhost:11434/api/tags', timeout=10.0)
    print('status', response.status_code)
    print(response.text[:500])
except Exception as exc:
    print(type(exc).__name__, exc)
