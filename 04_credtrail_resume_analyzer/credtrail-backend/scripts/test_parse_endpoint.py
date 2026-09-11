"""Send a job description to the FastAPI parse endpoint using proper JSON encoding.

Raw multiline text must never be pasted directly into a JSON body by hand.
The client should always place the text in a Python string and serialize it with
httpx/requests via the json= parameter so quotes, newlines, and other characters
are escaped correctly.
"""

from pathlib import Path

import httpx


def load_sample_job_description(path: str | None = None) -> str:
    if path is not None:
        return Path(path).read_text(encoding="utf-8")

    return """Senior Backend Engineer

We are looking for a backend engineer with strong experience in Python, FastAPI,
and PostgreSQL. The role requires building reliable APIs, writing tests, and
collaborating with product and frontend teams.

Responsibilities:
- Design and maintain RESTful services
- Work with Docker and CI/CD pipelines
- Mentor junior developers

Qualifications:
- 3+ years of Python development
- Experience with FastAPI and SQLAlchemy
- Strong problem-solving skills
"""


def main() -> None:
    job_description = load_sample_job_description(
        "sample_job_description.txt"
        if Path("sample_job_description.txt").exists()
        else None
    )

    url = "http://localhost:8000/api/jobs/parse"
    payload = {"job_description": job_description}

    try:
        with httpx.Client(timeout=120.0) as client:
            response = client.post(url, json=payload)
    except httpx.TimeoutException as exc:
        raise SystemExit(
            "Request timed out before the server returned a response. "
            "The server is likely still waiting on the Ollama model."
        ) from exc

    print(f"Status: {response.status_code}")
    print("Response body:")
    print(response.text)


if __name__ == "__main__":
    main()
