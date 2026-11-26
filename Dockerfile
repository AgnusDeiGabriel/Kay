FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8080 \
    KAY_DATA=/data/users.json

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY game.py server.py ./
COPY static ./static

# Itilizatè ki pa root; dosye /data a pou kont jwè yo (volim Docker).
RUN useradd --create-home --uid 1000 kay \
    && mkdir -p /data && chown kay:kay /data
USER kay
VOLUME ["/data"]

EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8080/', timeout=4)"

CMD ["python", "server.py"]
