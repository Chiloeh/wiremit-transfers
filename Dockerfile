FROM python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN useradd --create-home appuser && mkdir /app/data && chown appuser:appuser /app/data
COPY database.py fees.py main.py reports.py schema.sql seed.sql queries.sql ./
USER appuser
EXPOSE 8000
CMD ["sh", "-ec", "python database.py && exec python -m uvicorn main:app --host 0.0.0.0 --port 8000"]
