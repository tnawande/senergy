# 1. Build the React app
FROM node:22-slim AS web
WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN npm ci
COPY web/ ./
RUN npm run build

# 2. The Python server, with the built app copied in
FROM python:3.13-slim
# Lets this normal web server run on AWS Lambda. Ignored everywhere else.
COPY --from=public.ecr.aws/awsguru/aws-lambda-adapter:1.1.0 /lambda-adapter /opt/extensions/lambda-adapter
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY data/ data/
COPY senergy/ senergy/
COPY --from=web /web/dist web/dist
RUN python -m compileall -q senergy
ENV PYTHONUNBUFFERED=1 AWS_LWA_PORT=8080 AWS_LWA_READINESS_CHECK_PATH=/api/health
USER nobody
EXPOSE 8080
CMD ["uvicorn", "senergy.main:app", "--host", "0.0.0.0", "--port", "8080"]
