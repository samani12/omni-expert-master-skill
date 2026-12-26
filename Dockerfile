FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=7860

WORKDIR /app
COPY pyproject.toml README.md ./
COPY src ./src
COPY dashboard ./dashboard
COPY agency_skills ./agency_skills
RUN pip install --no-cache-dir .

EXPOSE 7860
CMD ["sh", "-c", "uvicorn omni_expert.api:app --app-dir src --host 0.0.0.0 --port ${PORT}"]
