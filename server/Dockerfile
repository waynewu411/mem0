FROM python:3.12-slim

WORKDIR /app

COPY server/requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

# Overlay fork's pgvector fix (quote_plus for DSN user/password) onto the
# PyPI-installed mem0ai. The fork patch lives at repo root, outside the
# original server/ build context, so the build context is the repo root.
COPY mem0/vector_stores/pgvector.py /usr/local/lib/python3.12/site-packages/mem0/vector_stores/pgvector.py

COPY server/ .

# Install system libpq for psycopg (requirements.txt pins bare `psycopg`)
RUN apt-get update && apt-get install -y --no-install-recommends libpq5 && rm -rf /var/lib/apt/lists/*

# gemini.py imports `google.genai` (google-genai package); requirements.txt only ships legacy google-generativeai
RUN pip install --no-cache-dir "google-genai>=1.0.0"

EXPOSE 8000

ENV PYTHONUNBUFFERED=1

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
