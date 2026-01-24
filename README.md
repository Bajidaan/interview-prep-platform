# AI Interview Prep Platform

A comprehensive AI-powered interview preparation platform with mock interviews, real-time feedback, and performance analytics.

## Tech Stack

### Backend
- **Framework**: FastAPI 0.109+
- **Database**: PostgreSQL 15+ with SQLAlchemy 2.0+
- **Cache**: Redis 7+
- **Task Queue**: Celery
- **AI**: Universal AI Interface Pattern (OpenAI, Anthropic)

### Frontend
- **Framework**: React 18 + TypeScript
- **Build Tool**: Vite
- **Styling**: Tailwind CSS + shadcn/ui
- **State**: Zustand + TanStack Query

## Quick Start

### Prerequisites
- Docker & Docker Compose
- Python 3.11+
- Node.js 18+

### Development Setup

1. Clone the repository:
```bash
git clone <repository-url>
cd interview-prep-platform
```

2. Copy environment files:
```bash
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env
```

3. Start with Docker Compose:
```bash
docker-compose up -d
```

4. Access the application:
- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs

## Project Structure

```
interview-prep-platform/
├── backend/          # FastAPI Python backend
├── frontend/         # React TypeScript frontend
├── infrastructure/   # IaC (Terraform, K8s, Nginx)
├── docs/             # Documentation
└── .github/          # CI/CD workflows
```

## License

MIT License
