FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends gcc && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt

COPY . .

ENV FLASK_ENV=production

EXPOSE 8080

CMD ["python", "-m", "gunicorn", "run:app", "--bind", "0.0.0.0:8080", "--workers", "2", "--timeout", "120"]
