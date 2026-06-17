FROM python:3.12-alpine AS builder
WORKDIR /app
COPY pyproject.toml requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt && \
    pip install --no-cache-dir redis pycryptodome cryptography uvicorn fastapi aiohttp orjson loguru xmltodict
COPY . .
RUN mkdir -p /app/data

FROM python:3.12-alpine
WORKDIR /app
COPY --from=builder /usr/local/lib/python3.12/site-packages /usr/local/lib/python3.12/site-packages
COPY --from=builder /app /app
ENV PYTHONUNBUFFERED=1
EXPOSE 9527
CMD ["python", "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "9527"]
