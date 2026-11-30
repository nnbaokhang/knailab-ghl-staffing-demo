FROM python:3.12-slim
WORKDIR /app
COPY app.py crm.py index.html ./
RUN useradd --system --uid 10001 --create-home demo && chmod 644 /app/* && chmod 755 /app && mkdir /data && chown demo:demo /data
USER demo
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 DEMO_HOST=0.0.0.0 DEMO_PORT=8080 DEMO_DB=/data/demo.db
EXPOSE 8080
CMD ["python", "app.py"]
