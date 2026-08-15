# Prism 2.0 🌈📖

**Prism 2.0** is an AI-powered academic paper analysis and research visualization platform. It ingests research papers (PDFs), processes mathematical equations, builds vector embeddings, and generates interactive visual graph insights and research summaries using multi-provider Large Language Models (LLMs).

---

## 🚀 Features

- 📄 **PDF Processing & Ingestion**: Parse complex research papers and extract structured content using PyMuPDF.
- 🧠 **Multi-LLM & Embedding Support**: Seamlessly integrate with OpenAI (`gpt-4o-mini`), Anthropic, Google Gemini, or run locally using Mock providers.
- ⚡ **Vector Search & Storage**: High-performance semantic paper search powered by PostgreSQL with `pgvector` and Redis caching.
- 📊 **Interactive Visualizations**: Dynamic knowledge graphs and formula rendering powered by KaTeX, Lucide React, and Framer Motion.
- 🛠️ **Asynchronous Task Workers**: Background job execution engine for processing large documents and multi-step AI reasoning workflows.

---

## 🛠️ Tech Stack

### Frontend
- **Framework**: Next.js 14 (App Router) & React 18
- **Styling**: Tailwind CSS & Framer Motion
- **Math Rendering**: KaTeX
- **Language**: TypeScript

### Backend
- **Framework**: FastAPI (Async Python)
- **Database**: PostgreSQL 16 with `pgvector` extension & Async SQLAlchemy
- **Caching & Queue**: Redis 7
- **AI / LLM Framework**: LangChain (`langchain-openai`, `langchain-anthropic`, `langchain-google-genai`)
- **Document Parsing**: PyMuPDF (`fitz`), SymPy, Matplotlib

---

## 📁 Repository Structure

```
Prism 2.0/
├── backend/                  # FastAPI backend application
│   ├── app/
│   │   ├── api/              # API endpoints & routes (papers, jobs, results)
│   │   ├── core/             # Configuration & logging
│   │   ├── database/         # Database models & sessions
│   │   ├── providers/        # LLM & Embedding provider implementations
│   │   ├── services/         # Core business logic
│   │   ├── workers/          # Background processing workers
│   │   └── main.py           # FastAPI main app entrypoint
│   ├── requirements.txt      # Python dependencies
│   └── tests/                # Async pytest test suites
├── frontend/                 # Next.js frontend application
│   ├── app/                  # App router pages & layouts
│   ├── components/           # UI and visualization components
│   ├── lib/                  # Utility functions & API client helpers
│   ├── public/               # Static assets
│   └── package.json          # Node.js dependencies & scripts
├── docker-compose.yml        # PostgreSQL (pgvector) & Redis docker services
├── .env.example              # Environment variables template
└── README.md                 # Project documentation
```

---

## ⚡ Getting Started

### Prerequisites

Ensure you have the following installed on your machine:
- [Docker](https://www.docker.com/) & Docker Compose
- [Python 3.11+](https://www.python.org/)
- [Node.js 18+](https://nodejs.org/) & `npm`

---

### Step 1: Environment Setup

1. Copy `.env.example` to create your local `.env` file:
   ```bash
   cp .env.example .env
   ```
2. Open `.env` and configure your API keys (e.g. `LLM_API_KEY`, `EMBEDDING_API_KEY`, or set `LLM_PROVIDER=mock` for testing without API keys).

---

### Step 2: Launch Database & Cache Services

Start PostgreSQL (`pgvector`) and Redis containers using Docker Compose:

```bash
docker-compose up -d
```

---

### Step 3: Backend Setup

1. Navigate to the `backend/` directory or run from the root using a virtual environment:
   ```bash
   # Create virtual environment
   python -m venv .venv

   # Activate virtual environment
   # On Windows (PowerShell):
   .venv\Scripts\Activate.ps1
   # On Linux/macOS:
   source .venv/bin/activate

   # Install dependencies
   pip install -r backend/requirements.txt
   ```

2. Run the FastAPI development server:
   ```bash
   uvicorn backend.app.main:app --reload --port 8000
   ```
   The backend API will be available at [http://localhost:8000](http://localhost:8000). Interactive API docs are located at [http://localhost:8000/docs](http://localhost:8000/docs).

---

### Step 4: Frontend Setup

1. Open a new terminal and navigate to `frontend/`:
   ```bash
   cd frontend
   npm install
   ```

2. Start the Next.js development server:
   ```bash
   npm run dev
   ```
   The web application will be live at [http://localhost:3000](http://localhost:3000).

---

## 🧪 Running Tests

To execute the backend pytest test suite:

```bash
pytest
```

---

## 📜 API Documentation

Once the backend is running, visit:
- **Swagger UI**: [http://localhost:8000/docs](http://localhost:8000/docs)
- **ReDoc**: [http://localhost:8000/redoc](http://localhost:8000/redoc)

---

## 📄 License

This project is licensed under the MIT License.
