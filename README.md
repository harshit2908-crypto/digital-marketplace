# Sahaja — Digital Marketplace & Empowerment

Sahaja is a local PBL demonstration for home-based makers and first-time digital sellers. It combines a small marketplace with beginner lessons, business practice activities, demo buyer orders, seller tools, and an administrator dashboard.

## Requirements

- Windows 10/11, Python 3.10 or newer, and Node.js 20 or newer.
- Internet is needed once to install the Python and npm packages. The running demo uses a local SQLite database, local uploads, and locally installed frontend packages. No cloud database, payment service, or external product image is used.

## Start the application

Open this folder (`D:\VS_CODE_Programs\digital-marketplace`) in VS Code. Use two PowerShell terminals.

**Terminal 1 — API**

```powershell
python -m pip install -r backend\requirements.txt
python -m uvicorn app:app --app-dir backend --reload --port 8000
```

**Terminal 2 — website**

```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```

Open <http://localhost:5173>. The API docs are at <http://localhost:8000/docs>.

The database and upload folders are created automatically at first launch. Keep the API terminal running while you use the site.

## Demo accounts

| Role | Email | Password |
| --- | --- | --- |
| Buyer | `buyer@sahaja.local` | `Buyer123!` |
| Seller | `seller1@sahaja.local` | `Seller123!` |
| Administrator | `admin@sahaja.local` | `Admin123!` |

The seed also creates five more seller accounts (`seller2` through `seller6`), all using `Seller123!`. New seller accounts stay pending until an administrator approves them.

## Reset demo data

Stop the API first, then run this from the project folder in PowerShell:

```powershell
Remove-Item .\database\marketplace.db
```

Start the API again. It recreates the database and seeds demo accounts and products. Uploaded files in `uploads` are kept; remove them manually only if you want to clear demo photos too.

## What is included

- Searchable, filterable product catalogue, product details, local cart, simulated checkout, saved orders, and order status updates.
- Buyer, seller, and administrator demo roles; seller approval; seller product add/edit/remove; admin seller review and listing view.
- Eight practical learning modules with short quizzes and saved quiz completion for signed-in users.
- Practice listing, profit calculator, order status exercise, and scam awareness activity.
- Seller overview, inventory, order management, estimated earnings, and monthly demo chart.
- English/Kannada navigation toggle, help FAQ, SQLite support requests, and responsive layouts.

## Notes

This is a local classroom prototype. Checkout does not take payment. Earnings and commission figures are examples. Seller stories are labelled as illustrative. The API uses local account IDs for role checks and is intended only for localhost demonstration, not public deployment or real customer data.
