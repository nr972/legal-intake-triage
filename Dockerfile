FROM python:3.12-slim

WORKDIR /app

COPY pyproject.toml .
COPY src/ src/
COPY data/sample/ data/sample/

RUN pip install --no-cache-dir .

EXPOSE 8000

CMD ["uvicorn", "legal_intake.main:app", "--host", "0.0.0.0", "--port", "8000"]
