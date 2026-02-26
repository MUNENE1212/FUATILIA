# SmartBiz v2 - Quick Start Guide

## 🚀 Get Up and Running in 5 Minutes

### Prerequisites
- Docker & Docker Compose
- Python 3.12+
- Node.js 20+

---

## Step 1: Start PostgreSQL Database

```bash
cd /media/munen/muneneENT/PROJ25/smartbiz/smartbiz-v2
docker-compose up -d postgres
```

Verify:
```bash
docker-compose ps
```

---

## Step 2: Run Database Migrations

```bash
cd backend
venv/bin/alembic -c alembic.ini upgrade head
```

Expected output:
```
Running upgrade -> 442a4a4d123e, Initial migration: tenants, organizations, users, roles, permissions
```

---

## Step 3: Seed Initial Data

```bash
venv/bin/python scripts/seed_auth.py
```

Expected output:
```
Starting database seeding...

✓ Created 34 permissions
✓ Created 5 roles
✓ Created default tenant and organization (ID: 1)

✓ Database seeding completed successfully!
```

---

## Step 4: Start Backend Server

```bash
venv/bin/uvicorn app.main:app --reload --port 8000
```

Expected output:
```
INFO:     Started server process [12345]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
```

---

## Step 5: Test the API

### Open API Documentation
```
http://localhost:8000/docs
```

### Register a New User

```bash
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "admin@smartbiz.io",
    "password": "AdminPass123!",
    "first_name": "Admin",
    "last_name": "User"
  }'
```

Response:
```json
{
  "success": true,
  "message": "Registration successful. Please check your email to verify your account.",
  "data": {
    "user": {
      "id": 1,
      "email": "admin@smartbiz.io",
      "full_name": "Admin User",
      "is_verified": false
    }
  }
}
```

### Login

```bash
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "admin@smartbiz.io",
    "password": "AdminPass123!"
  }'
```

Response:
```json
{
  "success": true,
  "message": "Login successful",
  "data": {
    "access_token": "eyJ0eXAiOiJKV1QiLCJhbGc...",
    "refresh_token": "eyJ0eXAiOiJKV1QiLCJhbGc...",
    "token_type": "bearer",
    "expires_in": 900,
    "user": {
      "id": 1,
      "email": "admin@smartbiz.io",
      "full_name": "Admin User",
      "is_verified": false,
      "roles": [],
      "organizations": []
    }
  }
}
```

### Get Current User (Replace YOUR_TOKEN)

```bash
curl -X GET http://localhost:8000/api/v1/auth/me \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

---

## Step 6: Start Frontend (Optional)

```bash
cd frontend
npm run dev
```

Access at: `http://localhost:3000`

---

## 🧪 Testing with HTTPie

**Install HTTPie:**
```bash
# On Ubuntu/Debian
sudo apt install httpie

# Or with pip
pip install httpie
```

**Register:**
```bash
http POST localhost:8000/api/v1/auth/register \
  email=user@example.com \
  password=SecurePass123! \
  first_name=John \
  last_name=Doe
```

**Login:**
```bash
http POST localhost:8000/api/v1/auth/login \
  email=user@example.com \
  password=SecurePass123!
```

**Get Current User:**
```bash
http GET localhost:8000/api/v1/auth/me \
  Authorization:"Bearer YOUR_ACCESS_TOKEN"
```

---

## 🐛 Troubleshooting

### PostgreSQL Connection Error
```bash
# Check if PostgreSQL is running
docker-compose ps postgres

# View logs
docker-compose logs postgres
```

### Migration Error
```bash
# Check database URL in .env
cat backend/.env | grep DATABASE_URL

# Recreate database
docker-compose down
docker-compose up -d postgres
# Wait 5 seconds for DB to start
venv/bin/alembic -c alembic.ini upgrade head
```

### Import Error
```bash
# Make sure you're in the backend directory
cd backend

# Use the virtual environment Python
venv/bin/python -c "from app.modules.auth.models import User; print('OK')"
```

---

## 📝 Environment Variables

**Backend `.env` (already configured):**
```bash
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/smartbiz_v2
JWT_SECRET_KEY=your-secret-key-here
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=15
REFRESH_TOKEN_EXPIRE_DAYS=7
```

**Frontend `.env.local` (create this):**
```bash
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_APP_NAME=SmartBiz v2
```

---

## 🎯 Next Steps

Once authentication is working:

1. **Assign Roles to User**
   - Seed script creates default roles (superadmin, admin, manager, cashier, viewer)
   - Use PostgreSQL to assign roles directly:
   ```sql
   INSERT INTO user_roles (user_id, role_id, created_at)
   VALUES (1, 1, NOW());  -- Assign superadmin role to user ID 1
   ```

2. **Create Organizations**
   - Use the seed script default organization (ID: 1)
   - Or create via API (endpoint coming soon)

3. **Build Business Modules**
   - Products/Inventory
   - Sales
   - Expenses
   - Debts
   - Cash Management

---

## 📚 API Endpoints Reference

### Authentication (`/api/v1/auth`)

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/register` | Create user account |
| POST | `/login` | Login with email/password |
| POST | `/refresh` | Refresh access token |
| GET | `/me` | Get current user profile |
| PATCH | `/me` | Update profile |
| POST | `/change-password` | Change password |
| POST | `/forgot-password` | Initiate password reset |
| POST | `/reset-password` | Reset password with token |
| POST | `/verify-email` | Verify email address |
| POST | `/logout` | Logout |

### Health Checks

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | API root |
| GET | `/health` | Health check |
| GET | `/docs` | Swagger UI documentation |

---

## 🔐 Default Credentials

**After seeding:**
- Default Tenant: `default` (ID: 1)
- Default Organization: `DEFAULT` (ID: 1)
- Superadmin Role: `superadmin` (ID: 1)

**No default user** - you must register first!

---

## ✅ Verification Checklist

- [ ] PostgreSQL running (`docker-compose ps`)
- [ ] Migrations applied (`alembic upgrade head`)
- [ ] Data seeded (`seed_auth.py`)
- [ ] Backend server running (`uvicorn`)
- [ ] Can access `/docs` (http://localhost:8000/docs)
- [ ] Can register user (`POST /api/v1/auth/register`)
- [ ] Can login (`POST /api/v1/auth/login`)
- [ ] Can access protected route (`GET /api/v1/auth/me`)

---

**That's it! You're ready to build! 🎉**

For detailed implementation status, see `IMPLEMENTATION_STATUS.md`
