FROM python:3.11-slim

ENV APP_HOME=/app
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR $APP_HOME
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY . ./

EXPOSE 5000
CMD ["sh", "-c", "gunicorn --bind :${PORT:-5000} --workers 1 --threads 8 app.main:app"]
