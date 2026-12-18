FROM python:3.12-slim

WORKDIR /app

COPY ipfs_node/requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY ipfs_node/ ./ipfs_node/

CMD ["python", "-m", "uvicorn", "ipfs_node.main:app", "--host", "0.0.0.0", "--port", "8000"]