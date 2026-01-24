# Deployment Guide

## Prerequisites

- Docker & Docker Compose
- Domain name (for production)
- SSL certificate (or use Let's Encrypt)

## Development Deployment

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

## Production Deployment

### 1. Environment Configuration

Copy and configure environment files:

```bash
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env
```

Update all sensitive values:
- `SECRET_KEY`: Generate secure random string
- `DATABASE_URL`: Production database URL
- `OPENAI_API_KEY`: Your OpenAI API key
- `ANTHROPIC_API_KEY`: Your Anthropic API key

### 2. Database Migration

```bash
docker-compose exec backend alembic upgrade head
```

### 3. SSL/TLS Setup

Use Let's Encrypt with certbot or your preferred certificate provider.

### 4. Monitoring

- **Health Check**: GET `/health`
- **Metrics**: Prometheus at `/metrics`
- **Logs**: Docker logs or ELK stack

## Scaling

### Horizontal Scaling

- Backend: Add more Uvicorn workers or containers
- Celery: Add more worker containers
- Frontend: CDN + multiple instances

### Database Scaling

- Read replicas for queries
- Connection pooling (PgBouncer)
