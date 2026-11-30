import httpx
from pathlib import Path

text = Path('sample_job_description.txt').read_text(encoding='utf-8')
payload = {'job_description': text}
with httpx.Client(timeout=600.0) as client:
    response = client.post('http://127.0.0.1:8000/api/jobs/parse', json=payload)
    print(response.status_code)
    print(response.text)
