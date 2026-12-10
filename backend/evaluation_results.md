# SLU Marketplace evaluation results

Run on 2026-12-10 06:04 with `python evaluate.py`.

## 1. Search quality (Precision@5)

144 labeled listings, at least 8 per topic. A result counts as relevant when its topic matches the query.

| Query | Relevant topic | Precision@5 |
|---|---|---|
| textbook | textbook | 1.00 |
| calculator | calculator | 1.00 |
| laptop | laptop | 1.00 |
| headphones | headphones | 0.80 |
| desk | desk | 0.80 |
| lamp | lamp | 1.00 |
| fridge | fridge | 1.00 |
| microwave | microwave | 1.00 |
| coffee | coffee | 1.00 |
| bike | bike | 1.00 |
| dumbbells | fitness | 0.80 |
| jacket | clothing | 0.80 |
| **Average** | | **0.93** |

## 2. Recommendation quality

For each topic, a new user views one item twice and saves a second item from that topic. Relevant items are the other listings of the same topic. *Popular only* is the baseline a brand new user gets. *Similar items* is measured on the item page, which shows 4 items.

| Topic | Recommended for you P@5 | Popular only P@5 | Similar items P@4 |
|---|---|---|---|
| bedding | 1.00 | 0.00 | 1.00 |
| bike | 1.00 | 0.00 | 1.00 |
| calculator | 1.00 | 0.20 | 1.00 |
| clothing | 1.00 | 0.00 | 1.00 |
| coffee | 1.00 | 0.20 | 1.00 |
| desk | 1.00 | 0.20 | 1.00 |
| fitness | 1.00 | 0.00 | 0.75 |
| fridge | 1.00 | 0.00 | 1.00 |
| headphones | 1.00 | 0.00 | 1.00 |
| kitchen | 1.00 | 0.00 | 1.00 |
| lamp | 1.00 | 0.00 | 0.75 |
| laptop | 1.00 | 0.00 | 1.00 |
| microwave | 1.00 | 0.00 | 0.75 |
| textbook | 1.00 | 0.20 | 1.00 |
| **Average** | **1.00** | **0.06** | **0.95** |

## 3. Speed

3144 listings and 20 users with view history. Times include the API and the database, measured in-process. Each search query runs once to warm up, then 20 times.

| Request | Calls | Median (ms) | 95th percentile (ms) | Slowest (ms) |
|---|---|---|---|---|
| Search (`GET /products?q=...`) | 240 | 60.2 | 77.0 | 109.2 |
| Browse all (`GET /products`) | 20 | 151.3 | 210.9 | 210.9 |
| Recommended for you (`GET /recommendations`) | 20 | 148.9 | 196.1 | 196.1 |
| Similar items (`GET /products/{id}/similar`) | 20 | 119.7 | 132.2 | 132.2 |

## 4. Overselling

An item with 5 in stock. 20 buyers each have 1 in their cart and press checkout at the same moment.

| Round | Orders placed | Turned away (409) | Stock left | Units sold | Status |
|---|---|---|---|---|---|
| 1 | 5 | 15 | 0 | 5 | sold |
| 2 | 5 | 15 | 0 | 5 | sold |
| 3 | 5 | 15 | 0 | 5 | sold |
| 4 | 5 | 15 | 0 | 5 | sold |
| 5 | 5 | 15 | 0 | 5 | sold |

Result: stock never went below 0 and exactly 5 units were sold every round.

## Notes

- The labeled listings are generated from `demo_data.py`, so each topic uses clear words. Real listings are messier, so real scores would be lower.
- *Popular only* is the same list for everyone, so it rarely matches one person's interest. This is why the personal recommendations matter.
- `GET /products` returns every matching listing with no paging, so browsing all 3000+ listings is the slowest call. Paging would be the next improvement.
