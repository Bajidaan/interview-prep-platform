# API Documentation

## Base URL

- Development: `http://localhost:8000`
- Production: `https://api.interviewprep.com`

## Authentication

All authenticated endpoints require a Bearer token in the Authorization header:

```
Authorization: Bearer <access_token>
```

## Endpoints

### Auth

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/auth/login` | Login with email/password |
| POST | `/api/v1/auth/register` | Create new account |
| POST | `/api/v1/auth/refresh` | Refresh access token |
| POST | `/api/v1/auth/logout` | Log out (client deletes its tokens) |
| POST | `/api/v1/auth/password-reset` | Request a reset (email not sent yet) |
| POST | `/api/v1/auth/password-reset/confirm` | Set a new password |

### Users

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/users/me` | Get current user |
| PATCH | `/api/v1/users/me` | Update current user |
| DELETE | `/api/v1/users/me` | Delete account |

### Interviews

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/interviews` | List user's interviews |
| POST | `/api/v1/interviews` | Create an interview with AI-written questions |
| GET | `/api/v1/interviews/{id}` | Get questions, answers and feedback |
| PUT | `/api/v1/interviews/{id}/questions/{question_id}/answer` | Save or replace an answer |
| POST | `/api/v1/interviews/{id}/complete` | Finish and score the interview |
| PATCH | `/api/v1/interviews/{id}` | Update title or notes |
| DELETE | `/api/v1/interviews/{id}` | Delete interview |

### Questions

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/questions` | List questions (with filters) |
| GET | `/api/v1/questions/{id}` | Get question by ID |
| POST | `/api/v1/questions` | Create question (admin) |

## Interactive Documentation

- Swagger UI: [http://localhost:8000/docs](http://localhost:8000/docs)
- ReDoc: [http://localhost:8000/redoc](http://localhost:8000/redoc)
