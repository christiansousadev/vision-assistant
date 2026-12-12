FROM python:3.12-slim-trixie
WORKDIR /srv
RUN pip install --no-cache-dir fastapi==0.121.2 uvicorn==0.38.0 'psycopg[binary]==3.2.9'
COPY app.py .
CMD ["uvicorn","app:app","--host","0.0.0.0","--port","8000"]
