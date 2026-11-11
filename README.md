# R3 Marketplace

CSCI 5360 Web Technologies project: a marketplace with search and recommendations.

**Part 1:** Auth0 login, buyer/seller roles, and protected FastAPI routes.

## Tech stack

- Frontend: React (Vite)
- Backend: FastAPI (Python)
- Database: PostgreSQL
- Login: Auth0

## Project structure

```
campus-marketplace/
├── backend/
│   ├── main.py          API routes
│   ├── auth.py          token checking and role checking
│   ├── database.py      PostgreSQL connection
│   ├── schema.sql       database tables
│   ├── test_auth.py     automated tests
│   ├── requirements.txt
│   └── .env.example
└── frontend/
    ├── src/
    │   ├── main.jsx         starts React and Auth0
    │   ├── App.jsx          main page
    │   ├── RoleChooser.jsx  buyer/seller picker
    │   ├── api.js           calls the backend
    │   └── index.css
    ├── package.json
    └── .env.example
```

## API routes

| Method | Route | Who can use it | Result |
|---|---|---|---|
| GET | /health | Anyone | `{"status": "ok"}` |
| GET | /me | Logged-in user | The user's row from the database |
| POST | /me/role | Logged-in user with no role yet | Saves `buyer` or `seller` |
| GET | /buyer/test | Buyers only | 200, or 403 for sellers |
| GET | /seller/test | Sellers only | 200, or 403 for buyers |

If there is no token or the token is bad, the API returns **401**.

## Setup

### 1. Database

```
psql -U postgres
CREATE DATABASE marketplace;
\q
psql -U postgres -d marketplace -f backend/schema.sql
```

### 2. Auth0

1. Create an **Application** of type **Single Page Application**.
2. In its settings, put `http://localhost:5173` in:
   - Allowed Callback URLs
   - Allowed Logout URLs
   - Allowed Web Origins
3. Create an **API** with the identifier `https://campus-marketplace-api`.

### 3. Backend

```
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

Fill in `.env`, then run:

```
uvicorn main:app --reload
```

The API runs at http://localhost:8000. You can try the routes at http://localhost:8000/docs.

### 4. Frontend

```
cd frontend
npm install
copy .env.example .env
```

Fill in `.env`, then run:

```
npm run dev
```

Open http://localhost:5173.

### 5. Tests

```
cd backend
pytest
```
