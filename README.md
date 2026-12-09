# SLU Marketplace

A marketplace where Saint Louis University students and staff buy and sell used items, and the SLU Bookstore sells official products.
Built for **CSCI 5360 Web Technologies**, project **R3: Marketplace with Search and Recommendations**.

## Features

**For buyers**
- Search listings by keyword (PostgreSQL full-text search with ranking and partial words)
- Filter by seller (students or SLU Bookstore), type, condition and price, and sort by best match, newest or price
- Save items with the heart button
- Add items to a cart, pick a quantity and check out
- Pay with the **test payment gateway** (no real money) or choose to pay the seller at pickup
- See past orders with payment status and receipt reference
- Message sellers and read every chat in one **Messages** inbox

**For sellers**
- Post items with up to 10 photos, one video (50 MB max), price, type, condition and quantity
- Edit or delete listings
- **Inventory:** each listing has a quantity. When a seller marks 1 of 5 as sold, the listing shows 4 left
- **Mark as sold:** record how many were sold and who bought them. When the last unit is sold, the item leaves the Buy page and moves to *Sold items*
- **Sold to:** a table of every sale (online orders and sales marked by hand) with buyer, quantity, total and date
- Dashboard numbers: items for sale, units in stock, units sold and total sales

**Accounts**
- Login with Auth0. Only `@slu.edu` emails, plus emails listed in `ALLOWED_EMAILS`, can use the app
- Emails listed in `BOOKSTORE_EMAILS` become **SLU Bookstore** accounts. Their listings get an official badge and their own filter

**Other**
- Report a listing or a problem. Reports are saved and emailed to the address in `REPORT_EMAIL_TO`
- Resources at SLU and Libraries at SLU pages
- Works on phones and desktops

## Tech stack

| Part | Technology |
|---|---|
| Frontend | React 18 with Vite |
| Backend | FastAPI (Python) |
| Database | PostgreSQL |
| Login | Auth0 |
| Tests | pytest |

## Project structure

```
campus-marketplace/
├── backend/
│   ├── main.py            starts the API and creates the database tables
│   ├── auth.py            checks Auth0 tokens and who is allowed in
│   ├── database.py        PostgreSQL connection
│   ├── schema.sql         all database tables
│   ├── products.py        listings, search, edit, delete, mark as sold
│   ├── media.py           photo and video uploads
│   ├── saved.py           saved items
│   ├── cart.py            cart and checkout
│   ├── payments.py        test payment gateway
│   ├── orders.py          buyer orders and seller sales
│   ├── chat.py            messages between buyers and sellers
│   ├── reports.py         issue reports
│   ├── notify.py          report emails
│   ├── test_*.py          automated tests
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── App.jsx        login and landing page
│   │   ├── Dashboard.jsx  header, tabs and page switching
│   │   ├── BuyTab.jsx     search, filters and listings
│   │   ├── SellTab.jsx    inventory, sold items and sold to
│   │   ├── ProductPage.jsx
│   │   ├── CartPage.jsx   cart and payment form
│   │   ├── OrdersPage.jsx
│   │   ├── MessagesPage.jsx
│   │   └── ...
│   ├── package.json
│   └── .env.example
├── start-backend.bat      runs the backend on Windows
└── start-frontend.bat     runs the frontend on Windows
```

## Database tables

| Table | What it stores |
|---|---|
| users | Auth0 id, email, account type (student or bookstore) |
| products | listing details, quantity in stock, status (active, sold, removed) |
| product_media | photo and video file names for each listing |
| saved_items | items a user saved |
| cart_items | each buyer's cart |
| orders, order_items | checkouts and the items in them |
| payments | test card payments (brand, last 4 digits and reference only) |
| sale_records | sales a seller marked by hand (sold to, quantity, price) |
| conversations, messages | chats about a listing, with read tracking |
| reports | issue reports |

## Setup

You need Python 3.10 or newer, Node.js 18 or newer, PostgreSQL and a free Auth0 account.

### 1. Database

```
psql -U postgres -c "CREATE DATABASE marketplace;"
```

The backend creates and updates all tables when it starts, so you don't need to run `schema.sql` yourself.

### 2. Auth0

1. Create a **Single Page Application**. Add `http://localhost:5173` to Allowed Callback URLs, Allowed Logout URLs and Allowed Web Origins.
2. Create an **API** with the identifier `https://campus-marketplace-api`.
3. Create a **Login / Post Login** Action, deploy it and add it to the Login flow:

```js
exports.onExecutePostLogin = async (event, api) => {
  const allowedEmails = [];
  const email = (event.user.email || "").toLowerCase();
  const allowed = email.endsWith("@slu.edu") || allowedEmails.includes(email);

  if (!allowed) {
    api.access.deny("Please sign up with your @slu.edu email.");
    return;
  }
  if (!event.user.email_verified) {
    api.access.deny("Please verify your email first, then log in again.");
    return;
  }
  api.accessToken.setCustomClaim("https://marketplace-api/email", email);
};
```

Put the same extra emails in `allowedEmails` here and in `ALLOWED_EMAILS` and `BOOKSTORE_EMAILS` in the backend `.env`.

### 3. Backend

```
cd backend
python -m venv venv
venv\Scripts\activate          (Mac/Linux: source venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env         (Mac/Linux: cp .env.example .env)
```

Fill in `backend/.env`:

| Setting | Meaning |
|---|---|
| DATABASE_URL | `postgresql://postgres:PASSWORD@localhost:5432/marketplace` |
| AUTH0_DOMAIN | your Auth0 domain |
| AUTH0_AUDIENCE | `https://campus-marketplace-api` |
| FRONTEND_URL | `http://localhost:5173` |
| ALLOWED_EMAILS | extra non-SLU emails that may log in, separated by commas |
| BOOKSTORE_EMAILS | emails that act as the SLU Bookstore, separated by commas |
| REPORT_EMAIL_TO | where report emails go |
| SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD | email server login. For Gmail use `smtp.gmail.com`, port `587` and an App Password |

Start it:

```
uvicorn main:app --reload --port 8000
```

### 4. Frontend

```
cd frontend
npm install
copy .env.example .env
npm run dev
```

Fill in `frontend/.env` with your Auth0 domain, SPA client id, the API identifier and `VITE_API_URL=http://localhost:8000`, then open http://localhost:5173.

On Windows you can also double-click `start-backend.bat` and `start-frontend.bat` after the first setup.

## Test payment gateway

Checkout has a card form that works like a real payment page but never charges money. It only accepts these test cards:

| Card number | Result |
|---|---|
| 4242 4242 4242 4242 | Approved (Visa) |
| 5555 5555 5555 4444 | Approved (Mastercard) |
| 4000 0000 0000 0002 | Declined |
| 4000 0000 0000 9995 | Insufficient funds |

Use any future expiry date and any 3-digit CVC. The server checks the card number (Luhn check), expiry and CVC. A declined card changes nothing: stock and the cart stay the same. Only the card brand, last 4 digits and a reference like `PAY-3F9A21C0` are saved. The full card number and CVC are never stored.

## API routes

Every route except `/health` needs a logged-in user (`Authorization: Bearer <token>`). Without a valid token the API returns **401**.

| Method | Route | What it does |
|---|---|---|
| GET | /health | Health check |
| GET | /me | Current user |
| GET | /products | Search and filter listings (`q`, `category`, `condition`, `min_price`, `max_price`, `seller`, `sort`) |
| POST | /products | Create a listing with photos, video and quantity |
| GET | /products/mine | Your listings with chat and sold counts |
| GET | /products/{id} | One listing |
| PUT | /products/{id} | Edit your listing |
| DELETE | /products/{id} | Delete your listing |
| POST | /products/{id}/sold | Mark some or all units sold (`quantity`, `sold_to`) |
| POST | /products/{id}/relist | Put a sold out item back on sale |
| POST, DELETE | /products/{id}/save | Save or unsave an item |
| GET | /saved | Your saved items |
| GET, POST | /cart | See your cart or add an item |
| PATCH, DELETE | /cart/{product_id} | Change quantity or remove |
| POST | /checkout | Place the order and pay by test card or at pickup |
| GET | /orders | Your orders with payment details |
| GET | /sales | Everything you sold, with buyer and quantity |
| GET | /conversations | Your inbox |
| GET | /conversations/unread | Unread message count |
| GET, POST | /products/{id}/conversations | Chats about a listing, or start one |
| GET, POST | /conversations/{id}/messages | Read or send messages |
| POST | /reports | Send a report |
| GET | /reports/mine | Your reports |

## Running the tests

```
cd backend
venv\Scripts\activate
pytest
```

Tests that need a real database only run when `TEST_DATABASE_URL` points to a separate, empty test database (they delete its data):

```
psql -U postgres -c "CREATE DATABASE marketplace_test;"
set TEST_DATABASE_URL=postgresql://postgres:PASSWORD@localhost:5432/marketplace_test
pytest
```

These cover checkout, two buyers racing for the last item (only one wins, stock never goes below 0), marking items sold, the test payment gateway, the messages inbox and the bookstore filter.
