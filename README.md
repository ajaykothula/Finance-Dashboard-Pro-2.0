# Finance Dashboard Pro v2.0

A comprehensive personal finance management application built with Flask, featuring:

- **Dashboard** with financial health score, charts, and summaries
- **Transactions** with CRUD, search, filter, pagination, tags, split, and bulk delete
- **Wallets** with automatic balance updates and transfer history
- **Transfers** between wallets with fee tracking
- **Budgets** with period-based limits and progress tracking
- **Savings Goals** with contribution tracking
- **Recurring Transactions** with auto-processing
- **Universal Import Engine** supporting CSV, Excel, JSON, OFX, QIF with auto column detection
- **Export** to Excel and CSV
- **Reports** - 12 report types (Balance Sheet, P&L, Cash Flow, General Ledger, Journal Entries, Trial Balance, Budget, Savings, Wallet, Financial Ratios, Monthly, Yearly) with PDF/Excel/CSV export
- **Analytics** with 8 Chart.js visualizations
- **AI Finance Assistant** with proactive alerts and notifications
- **Profile** with picture upload, theme preference, and login history
- **Settings** with configurable preferences
- **Audit Log** tracking all user actions
- **Admin Panel** with user management, roles, backup/restore, mail settings, and system logs
- **Light/Dark mode** with persistent preference
- **Responsive design** for mobile and desktop

## Quick Start

```bash
pip install -r requirements.txt
python app.py
```

Visit `http://localhost:5000` and register an account, or use the demo admin:
- Email: `admin@financedashboard.com`
- Password: `admin123`

## Tech Stack

- **Backend**: Flask, Flask-Login, SQLite
- **Frontend**: Jinja2 templates, Chart.js, vanilla CSS/JS
- **Reports**: ReportLab (PDF), OpenPyXL (Excel)
- **Import**: Pandas, openpyxl

## Project Structure

```
FinanceDashboard/
├── app.py              # Entry point
├── config.py           # Configuration
├── requirements.txt   # Dependencies
├── database/           # DB init and helpers
├── models/             # Data models
├── routes/             # URL routes (blueprints)
├── services/           # AI engine, backup, import
├── utils/              # Helpers, exporters, PDF, import engine
├── templates/          # HTML templates
└── static/             # CSS and JavaScript
```

## License

MIT
