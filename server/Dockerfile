FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Install system libpq for psycopg (requirements.txt pins bare `psycopg`)
RUN apt-get update && apt-get install -y --no-install-recommends libpq5 && rm -rf /var/lib/apt/lists/*

# gemini.py imports `google.genai` (google-genai package); requirements.txt only ships legacy google-generativeai
RUN pip install --no-cache-dir "google-genai>=1.0.0"

# URL-encode user/password in the pgvector DSN (base64 passwords with / or + break psycopg URL parsing)
RUN python3 - <<'EOF'
import pathlib
p = pathlib.Path('/usr/local/lib/python3.12/site-packages/mem0/vector_stores/pgvector.py')
s = p.read_text()
old = 'connection_string = f"postgresql://{user}:{password}@{host}:{port}/{dbname}"'
new = 'connection_string = f"postgresql://{quote_plus(user)}:{quote_plus(password)}@{host}:{port}/{dbname}"'
assert s.count(old) == 1, 'pgvector.py connection_string layout changed'
s = s.replace(old, new, 1)
old_imp = 'from urllib.parse import parse_qsl, urlencode, urlsplit'
new_imp = 'from urllib.parse import parse_qsl, quote_plus, urlencode, urlsplit'
assert s.count(old_imp) == 1, 'pgvector.py import layout changed'
s = s.replace(old_imp, new_imp, 1)
p.write_text(s)
EOF

EXPOSE 8000

ENV PYTHONUNBUFFERED=1

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
