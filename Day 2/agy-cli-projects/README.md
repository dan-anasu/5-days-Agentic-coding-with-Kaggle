# BigQuery Pulse — Developer Release Tracker

BigQuery Pulse is a modern developer dashboard that aggregates Google BigQuery release notes and simplifies sharing updates to Twitter/X with pre-formatted snippets and character budgeting.

---

## 🚀 Features

- **Automated RSS Feed Ingestion**: Connects directly to the official GCP BigQuery release notes feed.
- **Granular Parsing**: Splits daily aggregated entries into individual update cards (e.g. features, bug fixes, deprecations).
- **In-Memory Caching**: Implements a 10-minute cache with automatic fallback to stale cache during feed downtime.
- **Client-side Filtering & Searching**: Instantly filter updates by category or search through content.
- **Interactive Social Composer**: Automatically drafts structured tweets, tracks character budgets (including the 23-char limit for URLs), and supports tag injections.

---

## 🛠️ Project Structure

```text
├── app.py                   # Flask Server logic, Atom ingestion, and parsing
├── requirements.txt         # Python project dependencies
├── static/
│   ├── css/
│   │   └── styles.css       # Nebula dark-mode theme & responsive layout
│   └── js/
│       └── app.js           # Client-side dynamic state, rendering & events
├── templates/
│   └── index.html           # Dashboard template
└── .gitignore               # Ignored files (e.g. __pycache__, environments)
```

---

## 💻 Getting Started

### Prerequisites
- Python 3.8 or higher installed.

### Installation
1. Clone the repository:
   ```bash
   git clone https://github.com/dan-anasu/Anas-event-talks-app.git
   cd Anas-event-talks-app
   ```

2. Create and activate a virtual environment:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

### Running Locally
Run the Flask server:
```bash
python3 app.py
```

The application will start on `http://localhost:5000`. Open your browser and navigate to this address.

---

## 📡 API Endpoints

### `GET /api/release-notes`
Fetches parsed release notes.
* **Query Parameters**:
  * `refresh=true` (optional): Force-reloads feed data bypassing cache.
* **Response Sample**:
  ```json
  {
    "cached_at": 1718974800,
    "expires_at": 1718975400,
    "updates": [
      {
        "id": "entry-id-0",
        "category": "Feature",
        "date": "June 17, 2026",
        "html_content": "<p>Content...</p>",
        "text_content": "Content...",
        "link": "https://cloud.google.com/..."
      }
    ]
  }
  ```
