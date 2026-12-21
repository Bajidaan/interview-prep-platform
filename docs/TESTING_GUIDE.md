# Phase 2: Quick Testing Guide

## 🚀 Quick Start

### 1. Setup

```powershell
# Navigate to backend directory
cd e:\project\interview_prep\interview-prep-platform\backend

# Install dependencies (if not already installed)
pip install -r requirements.txt

# Generate a secret key
python -c "import secrets; print(secrets.token_urlsafe(32))"
# Copy the output and add to .env as SECRET_KEY
```

### 2. Create `.env` File

Create `e:\project\interview_prep\interview-prep-platform\backend\.env`:

```env
DEBUG=True
ENVIRONMENT=development
SECRET_KEY=paste-your-generated-key-here-must-be-32-chars-minimum
DATABASE_URL=postgresql+asyncpg://postgres:0000@localhost:5432/interview_prep
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=7
ALGORITHM=HS256
```

### 3. Start the Server

```powershell
uvicorn app.main:app --reload --port 8000
```

### 4. Open API Documentation

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

---

## 🧪 Testing with Swagger UI (Recommended for Manual Testing)

### Step 1: Register a User

1. Go to http://localhost:8000/docs
2. Find `POST /api/v1/auth/register`
3. Click "Try it out"
4. Enter:
   ```json
   {
     "email": "test@example.com",
     "password": "SecurePass123!",
     "password_confirm": "SecurePass123!",
     "full_name": "Test User"
   }
   ```
5. Click "Execute"
6. **Copy the `access_token` from the response**

### Step 2: Authorize in Swagger

1. Click the "Authorize" button (🔒 icon) at the top right
2. Enter: `Bearer YOUR_ACCESS_TOKEN_HERE`
3. Click "Authorize"
4. Now all authenticated endpoints will work!

### Step 3: Test Authenticated Endpoints

Try these endpoints:
- `GET /api/v1/users/me` - View your profile
- `PATCH /api/v1/users/me` - Update your profile
- `POST /api/v1/auth/refresh` - Refresh your token

---

## 💻 Testing with curl (Advanced)

### 1. Register a User

```powershell
curl -X POST "http://localhost:8000/api/v1/auth/register" `
  -H "Content-Type: application/json" `
  -d '{
    "email": "test@example.com",
    "password": "SecurePass123!",
    "password_confirm": "SecurePass123!",
    "full_name": "Test User"
  }'
```

**Save the access_token from response!**

### 2. Login

```powershell
curl -X POST "http://localhost:8000/api/v1/auth/login" `
  -H "Content-Type: application/json" `
  -d '{
    "email": "test@example.com",
    "password": "SecurePass123!"
  }'
```

### 3. Get Current User (Authenticated)

```powershell
# Replace YOUR_TOKEN with actual access_token
curl -X GET "http://localhost:8000/api/v1/users/me" `
  -H "Authorization: Bearer YOUR_TOKEN"
```

### 4. Update Profile (Authenticated)

```powershell
curl -X PATCH "http://localhost:8000/api/v1/users/me" `
  -H "Authorization: Bearer YOUR_TOKEN" `
  -H "Content-Type: application/json" `
  -d '{
    "full_name": "Updated Name"
  }'
```

### 5. Refresh Token

```powershell
# Replace YOUR_REFRESH_TOKEN with actual refresh_token
curl -X POST "http://localhost:8000/api/v1/auth/refresh" `
  -H "Content-Type: application/json" `
  -d '{
    "refresh_token": "YOUR_REFRESH_TOKEN"
  }'
```

### 6. Password Reset Request

```powershell
curl -X POST "http://localhost:8000/api/v1/auth/password-reset" `
  -H "Content-Type: application/json" `
  -d '{
    "email": "test@example.com"
  }'
```

### 7. OAuth Google Redirect

```powershell
curl -X GET "http://localhost:8000/api/v1/auth/oauth/google" `
  -L
```

### 8. Health Check

```powershell
curl -X GET "http://localhost:8000/api/v1/auth/health"
```

---

## 🧪 Testing with Postman

1. **Import Collection**: Create a new collection called "Interview Prep API"

2. **Set Environment Variables**:
   - `base_url`: `http://localhost:8000`
   - `access_token`: (will be set after login)
   - `refresh_token`: (will be set after login)

3. **Create Requests**:

   **Register**:
   - Method: POST
   - URL: `{{base_url}}/api/v1/auth/register`
   - Body (JSON):
     ```json
     {
       "email": "test@example.com",
       "password": "SecurePass123!",
       "password_confirm": "SecurePass123!",
       "full_name": "Test User"
     }
     ```
   - Test Script:
     ```javascript
     if (pm.response.code === 201) {
         var json = pm.response.json();
         pm.environment.set("access_token", json.tokens.access_token);
         pm.environment.set("refresh_token", json.tokens.refresh_token);
     }
     ```

   **Get Current User**:
   - Method: GET
   - URL: `{{base_url}}/api/v1/users/me`
   - Headers:
     - `Authorization`: `Bearer {{access_token}}`

---

## 🔍 Response Examples

### Successful Registration (201)

```json
{
  "user": {
    "id": "123e4567-e89b-12d3-a456-426614174000",
    "email": "test@example.com",
    "full_name": "Test User",
    "is_active": true,
    "avatar_url": null,
    "created_at": "2026-02-08T14:30:00Z"
  },
  "tokens": {
    "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "token_type": "bearer",
    "expires_in": 1800
  }
}
```

### Email Already Exists (409)

```json
{
  "detail": "Email test@example.com is already registered"
}
```

### Invalid Token (401)

```json
{
  "detail": "Could not validate credentials"
}
```

### Validation Error (422)

```json
{
  "detail": [
    {
      "type": "value_error",
      "loc": ["body", "password_confirm"],
      "msg": "Passwords do not match",
      "input": "DifferentPass123!"
    }
  ]
}
```

---

## ✅ Test Checklist

- [ ] Server starts without errors
- [ ] Can access Swagger UI at /docs
- [ ] Can register a new user
- [ ] Can login with registered credentials
- [ ] Receive valid JWT tokens
- [ ] Can access /users/me with token
- [ ] Can update profile
- [ ] Can refresh token
- [ ] Invalid token returns 401
- [ ] Duplicate email registration returns 409
- [ ] Passwords must match on registration
- [ ] Can request password reset
- [ ] OAuth redirect works (Google/GitHub)

---

## 🐛 Troubleshooting

### Issue: "Module not found"
```powershell
pip install -r requirements.txt
```

### Issue: "Database connection error"
- Ensure PostgreSQL is running
- Check DATABASE_URL in .env
- Verify database exists: `interview_prep`

### Issue: "Invalid SECRET_KEY"
- Must be at least 32 characters
- Generate new one:
  ```powershell
  python -c "import secrets; print(secrets.token_urlsafe(32))"
  ```

### Issue: "uvicorn: command not found"
```powershell
pip install uvicorn
```

### Issue: "Token expired"
- Request a new token via /auth/refresh
- Or login again

---

## 📋 Required Tools

- **Python**: 3.10+
- **PostgreSQL**: 12+
- **Tools** (choose one):
  - Web Browser (Swagger UI - easiest!)
  - curl (command line)
  - Postman (GUI)
  - HTTPie (command line alternative)

---

## 🎯 Quick Validation Test

Run this to verify everything works:

```powershell
# 1. Start server (in one terminal)
uvicorn app.main:app --reload

# 2. In another terminal, run health check
curl http://localhost:8000/api/v1/auth/health

# Expected response:
# {"status":"healthy","service":"authentication","version":"1.0.0"}
```

**If you see this response, Phase 2 is working! 🎉**

---

## 📖 Additional Resources

- **Full Documentation**: `docs/PHASE2_SUMMARY.md`
- **API Spec**: http://localhost:8000/docs (when server running)
- **Architecture**: `docs/ARCHITECTURE.md`
- **Test Files**: `backend/tests/` (for code examples)

---

**Happy Testing!** 🚀
