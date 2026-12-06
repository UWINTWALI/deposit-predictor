# Deposit Predictor: FastAPI service with the saved model.
# Build:  docker build -t deposit-predictor .
# Run:    docker run -p 8000:8000 deposit-predictor      -> http://localhost:8000

# Python 3.14 + the pinned scikit-learn 1.9.0, so the pickle loads exactly as trained
FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PORT=8000

WORKDIR /srv

# dependencies first: this layer is reused when only the code changes
COPY requirements.txt .
RUN pip install -r requirements.txt

# only what the service needs: code, the web page and the trained model
COPY src/ src/
COPY app/ app/
COPY models/final_model.pkl models/model_metadata.json models/model_report.json models/

# do not run as root
RUN useradd --create-home appuser
USER appuser

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD python -c "import os, urllib.request; urllib.request.urlopen('http://127.0.0.1:%s/health' % os.environ.get('PORT', '8000'), timeout=4)"

# cloud hosts (Render, Railway, Cloud Run) set $PORT; locally it stays 8000
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT}"]
