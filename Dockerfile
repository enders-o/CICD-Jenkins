# Container image for the sample app (bonus: Docker deployment from Jenkins).
FROM python:3.12-slim
WORKDIR /app
COPY app.py .
CMD ["python", "app.py"]
