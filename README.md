# AI Interview Prep Platform

Practise job interviews: get questions tailored to a role, answer them, and receive scores and feedback.

**Status:** accounts and interview records work in the API. AI questions, scoring and the web screens are being built next.

## Tech Stack

### Backend
- **Framework**: FastAPI
- **Database**: PostgreSQL 15+ with SQLAlchemy 2.0+
- **AI**: Universal AI Interface Pattern (OpenAI, Anthropic)

### Frontend
- **Framework**: React 18 + TypeScript
- **Build Tool**: Vite
- **Styling**: Tailwind CSS
- **State**: Zustand + TanStack Query

## Quick Start

### Prerequisites
- Docker & Docker Compose
- Python 3.11+
- Node.js 22+

### Development Setup

1. Clone the repository:
```bash
git clone <repository-url>
cd interview-prep-platform
```

2. Copy environment files:
```bash
cp backend/.env.example backend/.env   # then set SECRET_KEY
cp frontend/.env.example frontend/.env
```

3. Start with Docker Compose:
```bash
docker compose up -d
```

   This also creates or updates the database tables.

4. Access the application:
- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs

### Run without Docker

You need PostgreSQL running and `backend/.env` filled in. Set
`DEFAULT_LLM_PROVIDER=fake` to try the app without an AI key. The scores are
then samples, and the results page says so.

Backend, from `backend/` with its virtual environment active:
```bash
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

Frontend, from `frontend/`:
```bash
npm install
npm run dev
```

### Put it online

See [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md).

### Tests

```bash
python -m pytest   # in backend/, needs TEST_DATABASE_URL
npm test           # in frontend/
npm run lint       # in frontend/
```

## Project Structure

```
interview-prep-platform/
├── backend/          # FastAPI Python backend
├── frontend/         # React TypeScript frontend
├── docs/             # Documentation
└── .github/          # CI/CD workflows
```

## License

MIT License
