# Budget App V2 Refactor

This version keeps the V1 features but begins organizing the project like a real application.

## Run

```bash
pip install flask
python app.py
```

Open:

```text
http://127.0.0.1:5000
```

## What changed

- `app.py` now focuses mostly on routes and page flow.
- `database.py` owns the SQLite connection and table setup.
- `helpers.py` owns reusable date/month helper functions.
- `finance_engine.py` owns calculations such as monthly summaries, charts data, and budget-vs-actual data.

## Current Features Preserved

- Budget setup
- Expected monthly income
- Categories
- Transactions
- Edit/delete transactions
- Edit/delete categories
- Month selector
- Dashboard charts
- Recurring transactions
- Category progress bars
- Month display as `Jul 2026`

## Next Phase 2 Feature

Financial Health Score.
