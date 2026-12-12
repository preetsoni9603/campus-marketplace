# SLU Marketplace

A marketplace where Saint Louis University students and staff buy and sell used items, and the SLU Bookstore sells official products.
Built for **CSCI 5360 Web Technologies**, project **R3: Marketplace with Search and Recommendations**.

## For graders

**Live app:** https://slu-marketplace.vercel.app (sign-in is limited to `@slu.edu` accounts). The commit to grade is listed in the technical report.

You need Python 3.10 or newer and PostgreSQL. The tests and the evaluation do not need Auth0, a `.env` file or the frontend.

### 1. Install the backend

```
cd backend
python -m venv venv
venv\Scripts\activate          (Mac/Linux: source venv/bin/activate)
pip install -r requirements.txt
```

### 2. Run the automated tests (about 10 seconds)

The database tests need a separate, empty database, because they delete its data.

```
psql -U postgres -c "CREATE DATABASE marketplace_test;"
set TEST_DATABASE_URL=postgresql://postgres:PASSWORD@localhost:5432/marketplace_test
pytest
```

On Mac/Linux use `export` instead of `set`.

**Expected:** `113 passed`. Without `TEST_DATABASE_URL` you will see `80 passed, 33 skipped`, because the database tests are skipped.

The tests check, among other things:
- search returns only items matching the words, type and price, with title matches first
- a listing with a negative price is rejected with 422 and not saved
- another user editing a listing gets 403 and the listing is unchanged
- checkout lowers stock once and saves the order
- two buyers racing for the last item give one 201 and one 409, and stock ends at 0
- the item page still works when the Claude API fails

### 3. Reproduce the report's evaluation (about 45 seconds)

```
psql -U postgres -c "CREATE DATABASE marketplace_eval;"
set EVAL_DATABASE_URL=postgresql://postgres:PASSWORD@localhost:5432/marketplace_eval
python evaluate.py
```

This rewrites `backend/evaluation_results.md`. **Expected:**

| Measure | Expected result |
|---|---|
| Search Precision@5, 12 queries | average **0.93** |
| Recommended for you vs. popular only, 14 topics | **1.00** vs. **0.06** |
| Similar items Precision@4 | **0.95** |
| 20 buyers check out 5 units at once, 5 rounds | every round: 5 orders, 15 turned away (409), 0 stock left |
| Search median time, 3,144 listings | under 200 ms (about 60 to 90 ms; times vary by machine) |

### 4. What you should see in the app

Follow [Setup](#setup) to run the app locally, then run `python seed_demo.py` in `backend` to add demo listings.

1. Log in with an `@slu.edu` account. The **Buy** tab shows listings and a **Recommended for you** row.
2. Search `calculator`. Calculators appear first; the filters narrow the results.
3. Open an item. You see photos, how many are left, the description, and **Similar items**. With `ANTHROPIC_API_KEY` set, an **AI overview** appears under the description.
4. Go to **Sell → + Add item** and post a listing. It appears under your items and on the Buy page for other users.
5. Add a student's item to the cart. Checkout asks for a **meetup spot and times**. After **Place order**, the order appears under **Orders**, the stock drops, and the seller sees the sale under **Sell**.
6. With two accounts, put the last unit of an item in both carts and check out with one, then the other. The second checkout shows a "sold out" message and no order is created.

## Features

**For buyers**
- Search listings by keyword (PostgreSQL full-text search with ranking and partial words)
- Filter by seller (students or SLU Bookstore), type, condition and price, and sort by best match, newest or price
- **Recommended for you**: a row of items picked from what you view, save, message about, add to your cart and buy (popular items for new users)
- **Similar items** on every item page, matched by type, words and price
- Save items with the heart button
- Add items to a cart, pick a quantity and check out
- Pay with the **test payment gateway** (no real money) or choose to pay the seller at pickup
- See past orders with payment status and receipt reference
- Message sellers and read every chat in one **Messages** inbox

**For sellers**
- **AI overview** on every item page: Claude looks at the listing's photos (up to 3) and reads its text, then writes a short paragraph for buyers about what the item is, what the photos show about its condition, and anything the photos show that the listing does not mention. It is made once, saved, and made again only after the seller edits the listing
- **Write with AI**: Claude writes a short, honest description from the item name, type, condition, optional notes and the first photo. The seller can edit it before posting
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
│   ├── recommendations.py recommended for you and similar items
│   ├── ai_writer.py       AI product descriptions with Claude, checks and fallback
│   ├── media.py           photo and video uploads (stored in the database)
│   ├── saved.py           saved items
│   ├── cart.py            cart and checkout
│   ├── payments.py        test payment gateway
│   ├── orders.py          buyer orders and seller sales
│   ├── chat.py            messages between buyers and sellers
│   ├── reports.py         issue reports
│   ├── notify.py          report emails
│   ├── demo_data.py       sample listings used by the two scripts below
│   ├── seed_demo.py       fills your database with demo listings
│   ├── evaluate.py        measures search, recommendations, speed and overselling
│   ├── evaluate_ai.py     checks AI descriptions for length, honesty and contact details
│   ├── evaluation_results.md
│   ├── test_*.py          automated tests
│   ├── passenger_wsgi.py  runs the API on cPanel hosting (e.g. GoDaddy) instead of Vercel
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
│   ├── .env.example
│   └── .env.production    backend address used by production builds
├── start-backend.bat      runs the backend on Windows
└── start-frontend.bat     runs the frontend on Windows
```

## Database tables

| Table | What it stores |
|---|---|
| users | Auth0 id, email, account type (student or bookstore) |
| products | listing details, quantity in stock, status (active, sold, removed) |
| product_media | photo and video file names for each listing |
| media_files | the photo and video files themselves |
| saved_items | items a user saved |
| cart_items | each buyer's cart |
| orders, order_items | checkouts, the items in them, and the meetup spot and times |
| payments | test card payments (brand, last 4 digits and reference only) |
| sale_records | sales a seller marked by hand (sold to, quantity, price) |
| conversations, messages | chats about a listing, with read tracking |
| product_views | how many times each user opened each listing (used for recommendations) |
| ai_requests | each AI description request (used for the hourly limit and timing) |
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
| ANTHROPIC_API_KEY | Claude API key for Write with AI. Leave empty to use the built-in description instead |
| AI_MODEL | Claude model, default `claude-haiku-5-5` |
| AI_HOURLY_LIMIT | AI descriptions each user can request per hour, default 10 |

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

## Deploy on Vercel

The app runs as two Vercel projects from this one repository, with a free Neon Postgres database.

1. **Backend project.** On vercel.com, click **Add New → Project**, import this repository, and set **Root Directory** to `backend`. Vercel finds the FastAPI `app` in `main.py` on its own.
2. **Database.** In the backend project, open **Storage → Create Database → Neon** and connect it. This adds `DATABASE_URL` for you. The tables are created on the first request.
3. **Backend settings.** Under **Settings → Environment Variables**, add the same values as `backend/.env`, plus `MAX_VIDEO_MB=2`. Set `FRONTEND_URL` to the frontend address from step 4, then redeploy.
4. **Frontend project.** Import the same repository again with **Root Directory** set to `frontend`. Add `VITE_AUTH0_DOMAIN`, `VITE_AUTH0_CLIENT_ID`, `VITE_AUTH0_AUDIENCE`, `VITE_API_URL` (the backend address) and `VITE_MAX_VIDEO_MB=2`.
5. **Auth0.** In your Auth0 application, add the frontend address to **Allowed Callback URLs**, **Allowed Logout URLs** and **Allowed Web Origins**.
6. **Demo data (optional).** Run `python seed_demo.py` on your computer with `DATABASE_URL` set to the Neon address.

Photos and videos are saved in the `media_files` table instead of a folder, because Vercel does not keep files written by the server. The browser shrinks photos before uploading, because Vercel accepts at most 4.5 MB per request.

## Test payment gateway

Checkout has a card form that works like a real payment page but never charges money. It only accepts these test cards:

| Card number | Result |
|---|---|
| 4242 4242 4242 4242 | Approved (Visa) |
| 5555 5555 5555 4444 | Approved (Mastercard) |
| 4000 0000 0000 0002 | Declined |
| 4000 0000 0000 9995 | Insufficient funds |

Use any future expiry date and any 3-digit CVC. The server checks the card number (Luhn check), expiry and CVC. A declined card changes nothing: stock and the cart stay the same. Only the card brand, last 4 digits and a reference like `PAY-3F9A21C0` are saved. The full card number and CVC are never stored.

## How recommendations work

Every time you open a listing that isn't yours, the view is saved in `product_views`. Your interest in an item is the sum of these points:

| Action | Points |
|---|---|
| View (counted up to 3 times) | 1 each |
| Save | 3 |
| Add to cart | 3 |
| Message the seller | 4 |
| Buy | 5 |

Each item for sale gets a score from 0 to 1:

- **50% type**: how much of your interest is in the same type (Books, Electronics, ...)
- **40% words**: how many words it shares with the items you liked (name counts twice, common words like "used" are ignored)
- **10% popularity**: views, saves and sales from everyone

Items you already looked at count half, so new items come first. Your own items, sold out items, and items in your cart or already bought are never recommended. New users with no history see the most popular items.

**Similar items** use the same idea for one listing: 50% same type, 40% shared words and 10% close price.

## How Write with AI works

1. The seller fills in the name, type and condition (and optional notes), then clicks **Write with AI**.
2. The backend checks the input and the seller's hourly limit (10 by default, stored in `ai_requests`).
3. It sends the details and the first photo to the Claude Messages API with rules: 2 to 4 honest sentences, only facts the seller gave or the photo shows, no invented brands, no prices or contact details.
4. My own checks clean the answer before the seller sees it: markdown is removed, any sentence with a phone number, email, link or price is dropped, the text is cut to 500 characters at a sentence end, and "needs some repair" is added if the item needs repair and the AI left it out.
5. If no API key is set, the AI times out (20 s) or the answer is too short, a built-in description is written from the details instead, so the button always works.

The **AI overview** on the item page uses the same call with all of the listing's photos (up to 3) and its text. The answer goes through the same checks, is saved in `products.ai_summary`, and is cleared when the seller edits the listing, so each listing costs one AI call until it changes. If AI is off or fails, the overview box is simply hidden from buyers.

The seller can edit the text before posting. Test it with `python evaluate_ai.py`, which checks the 36 demo items and writes `ai_evaluation_results.md`.

## Demo data

To fill the app with sample listings (6 students and the SLU Bookstore, with simple photos):

```
cd backend
python seed_demo.py
```

All demo accounts use emails like `demo.alex@slu.edu`. Remove them with `python seed_demo.py --remove`.

## Evaluation

`evaluate.py` measures the project on its own empty database (all data in it is deleted):

```
psql -U postgres -c "CREATE DATABASE marketplace_eval;"
set EVAL_DATABASE_URL=postgresql://postgres:PASSWORD@localhost:5432/marketplace_eval
python evaluate.py
```

It writes [`backend/evaluation_results.md`](backend/evaluation_results.md). Latest results:

| What | Result |
|---|---|
| Search Precision@5 (12 queries) | 0.93 |
| Recommended for you Precision@5 (14 topics) | 1.00, compared with 0.06 for popular items only |
| Similar items Precision@4 | 0.95 |
| Search speed with 3,144 listings (20 runs per query) | 60 ms median, 77 ms 95th percentile |
| Recommendations speed | 149 ms median |
| Overselling: 20 buyers, 5 in stock, 5 rounds | exactly 5 sold each round, 15 turned away, stock never below 0 |

The test listings are generated, so each topic uses clear words. Scores on real listings would be lower.

## API routes

Every route except `/health` needs a logged-in user (`Authorization: Bearer <token>`). Without a valid token the API returns **401**.

| Method | Route | What it does |
|---|---|---|
| GET | /health | Health check |
| GET | /me | Current user |
| GET | /products | Search and filter listings (`q`, `category`, `condition`, `min_price`, `max_price`, `seller`, `sort`) |
| POST | /products | Create a listing with photos, video and quantity |
| GET | /products/mine | Your listings with chat and sold counts |
| GET | /recommendations | Up to 8 items recommended for you, each with a reason |
| POST | /ai/describe | Write a description (`name`, `category`, `condition`, optional `notes` and `photo`) |
| GET | /products/{id}/ai-summary | The AI overview for a listing (made and saved on the first visit) |
| GET | /products/{id}/similar | Up to 4 items similar to this one |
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

These cover search with filters and ranking, invalid listings, checkout, meetup requests, two buyers racing for the last item (only one wins, stock never goes below 0), photos stored in the database, marking items sold, the test payment gateway, the messages inbox, the bookstore filter, recommendations and AI overviews.
