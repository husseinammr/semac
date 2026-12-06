# ---- stage 1: build the React app
FROM node:20-alpine AS web
WORKDIR /web
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# ---- stage 2: FastAPI serves API + built React files
FROM python:3.12-slim
WORKDIR /app
COPY backend/requirements.txt ./backend/requirements.txt
RUN pip install --no-cache-dir fastapi "uvicorn[standard]" sqlalchemy bcrypt pyjwt
COPY backend/app ./backend/app
COPY --from=web /web/dist ./frontend/dist
ENV SEMAC_DIST=/app/frontend/dist \
    SEMAC_DB=/tmp/semac.db \
    PYTHONUNBUFFERED=1
WORKDIR /app/backend
EXPOSE 8000
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
