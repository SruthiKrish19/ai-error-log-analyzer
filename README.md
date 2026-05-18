# AI Error Log Analyzer

An AI-powered error log analysis system that retrieves application logs from Grafana, uses **Claude AI** to perform automated error analysis, infer root causes, and generate fix recommendations — reducing error debugging time by ~80%.

![React](https://img.shields.io/badge/React-19-61DAFB?logo=react)
![Python](https://img.shields.io/badge/Python-Flask-3776AB?logo=python)
![Claude AI](https://img.shields.io/badge/Claude_AI-Anthropic-D97757?logo=anthropic)
![LangGraph](https://img.shields.io/badge/LangGraph-Workflow-10A37F)
![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-06B6D4?logo=tailwindcss)

## Features

- **Automated Log Retrieval** — Fetches error logs from Grafana/Loki with configurable time ranges and parallel chunk processing
- **AI-Powered Error Analysis** — Claude AI identifies error types, root causes, affected files, and severity levels
- **Code Solution Generation** — Generates fixed code snippets with explanations, best practices, and prevention tips
- **Metrics Dashboard** — Tracks request counts, success rates, response times, top endpoints, and week-over-week comparisons
- **Error Categorization** — Auto-classifies errors into DB, Auth, Connection, Validation, and other categories
- **Mock Data Mode** — Run the full application without Grafana using realistic mock data

## Architecture

```
┌─────────────┐     ┌──────────────┐     ┌────────────────┐
│   Grafana    │────▶│  Flask API   │────▶│  Claude AI     │
│   (Loki)    │     │  (Python)    │     │  (LangGraph)   │
└─────────────┘     └──────┬───────┘     └────────────────┘
       │                   │
  Mock Data ◄──┐    ┌──────▼───────┐
  (demo mode)  │    │   SQLite     │
               │    │  Databases   │
               │    └──────┬───────┘
               │           │
               │    ┌──────▼───────┐
               └───▶│  React UI    │
                    │  (TypeScript)│
                    └──────────────┘
```

### AI Pipeline (LangGraph Workflows)

1. **Log Analyzer** — Loads error + context logs → AI identifies error type, root cause, file locations, solutions
2. **Request Analyzer** — Parses request logs → AI extracts API details, user/account info, timing data
3. **Code Solution Generator** — Reads AI analysis + source code → AI generates fixed code with explanations

## Tech Stack

| Layer | Technologies |
|-------|-------------|
| **Frontend** | React 19, TypeScript, Tailwind CSS, Redux Toolkit |
| **Backend** | Python, Flask, LangGraph, LangChain |
| **AI** | Claude AI (Anthropic API), Prompt Engineering |
| **Data** | SQLite, Grafana/Loki |
| **DevOps** | Docker-ready, Environment-based config |

## Quick Start

### Prerequisites
- Python 3.12+
- Node.js 18+
- [Anthropic API Key](https://console.anthropic.com/)

### 1. Backend Setup

```bash
cd backend

# Create and activate virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -e .
# or: uv sync

# Configure environment
cp .env.example .env
# Edit .env and add your ANTHROPIC_API_KEY
```

### 2. Frontend Setup

```bash
cd frontend
npm install
```

### 3. Run (Mock Data Mode)

```bash
# Terminal 1 - Backend
cd backend
python app.py
# Databases auto-seed with mock data on first run

# Terminal 2 - Frontend
cd frontend
npm start
```

Open http://localhost:3000 — the app is ready with mock data!

### 4. Run (Live Grafana Mode)

Set `USE_MOCK_DATA=false` in `.env` and configure your Grafana credentials:

```env
USE_MOCK_DATA=false
GRAFANA_URL=https://your-grafana.com/api/ds/query
GRAFANA_SESSION_COOKIE=your_session_cookie
DATASOURCE_UID=250
NAMESPACE=your-namespace
APP_NAME=your-app
```

## Pages

### Dashboard
- Total requests, success rate, avg response time
- Top endpoints, HTTP methods, status code distribution
- Week-over-week comparison with trend indicators

### Error Logs
- All error requests with categorization badges
- Expandable error messages per request
- Time range selector and refresh capability

### Error Analyzer
- Request context: method, path, status, timing
- AI-generated root cause analysis and suggestions
- Affected files with code snippets
- Generated code fixes with best practices

## API Endpoints

### Error Analysis
| Endpoint | Description |
|----------|-------------|
| `GET /error/requests` | List all error requests |
| `GET /error/details?req_id=X` | Full error details + logs |
| `GET /error/suggestions?req_id=X` | AI analysis & suggestions |
| `GET /error/solutions?req_id=X` | AI code solutions |
| `GET /error/categories/stats` | Error category statistics |
| `GET /error/requests/refresh` | Refresh error data |

### Dashboard
| Endpoint | Description |
|----------|-------------|
| `GET /dashboard/metrics` | Current week metrics |
| `GET /dashboard/comparison` | Week-over-week comparison |
| `GET /dashboard/raw` | Raw request log data |
| `GET /dashboard/refresh` | Refresh dashboard data |

## License

MIT
