FROM python:3.12-slim
WORKDIR /app
COPY --chmod=644 profile.py .
ENTRYPOINT ["python", "/app/profile.py", "/input", "/output"]
