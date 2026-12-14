FROM python:3.11-slim

WORKDIR /app
ENV PYTHONUNBUFFERED=1 BAZI_HOST=0.0.0.0 PYTHONDONTWRITEBYTECODE=1

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY bazi ./bazi
COPY run.py ./

USER 65534:65534
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s CMD python -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8000/healthz')" || exit 1

CMD ["python", "run.py"]
