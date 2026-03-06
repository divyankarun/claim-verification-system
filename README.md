# 🛡️ ClaimGuardAI — Insurance Claim Verification System

An advanced, offline-first insurance claim verification system orchestrated using **LangGraph** and served via **FastAPI**. Integrates Computer Vision (ViT), NLP Embeddings (BERT), and an LLM-powered **RAG Policy Chatbot** (Ollama) to dynamically verify automobile insurance claims.

---

## Architecture Overview

| Layer | Technology | Purpose |
|-------|-----------|---------|
| **Orchestration** | LangGraph | Stateful, directed graph for claim processing pipeline |
| **Backend API** | FastAPI + Uvicorn | REST endpoints, SSE streaming, static file serving |
| **Computer Vision** | Google ViT (`vit-base-patch16-224`) | Damage photo classification via Hugging Face API |
| **Embeddings** | Sentence-Transformers (BERT) | Semantic similarity for damage ↔ description matching |
| **RAG Chatbot** | Ollama (`qwen3:8b`) | Policy Q&A grounded in `insurance_policy_rag.docx` |
| **Frontend** | React + Vite + TailwindCSS + MUI | Glassmorphic UI with real-time SSE updates |

---

## Prerequisites

Make sure the following are installed on your machine before proceeding:

| # | Requirement | Install Guide |
|---|-------------|---------------|
| 1 | **Python 3.10+** | [python.org](https://www.python.org/downloads/) |
| 2 | **Node.js 18+** & **npm** | [nodejs.org](https://nodejs.org/) |
| 3 | **Ollama** | [ollama.com/download](https://ollama.com/download) |
| 4 | **Git** | [git-scm.com](https://git-scm.com/) |

---

## 🚀 Quick Start (Step-by-Step)

### 1. Clone the Repository

```bash
git clone <your-repo-url>
cd botinsurance
```

### 2. Set Up Python Environment

Create and activate a virtual environment (recommended):

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS / Linux
python3 -m venv venv
source venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

### 3. Configure Environment Variables

Create a `.env` file in the project root (or edit the existing one):

```env
# Get your FREE token from: https://huggingface.co/settings/tokens
# Create a token with "Read" access (that's all you need)
HF_TOKEN=your_huggingface_token_here
```

### 4. Set Up Ollama (Local LLM)

The RAG chatbot uses Ollama to run a local LLM. Start the Ollama server and pull the required model:

```bash
# Start the Ollama server (keep this running in a separate terminal)
ollama serve

# Pull the LLM model used for policy Q&A
ollama pull qwen3:8b
```

> **Note:** Ollama must be running on `http://localhost:11434` for the chatbot to work.

### 5. Start the Backend Server

From the project root directory:

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

On first startup, the server will:
- Initialize the ViT vision model pipeline
- Index `insurance_policy_rag.docx` into local vector chunks for RAG retrieval

You should see:

```
INFO:     Uvicorn running on http://0.0.0.0:8000
```

### 6. Install & Start the Frontend

Open a **new terminal**, navigate to the frontend directory, and install dependencies:

```bash
cd app/Claim Verification Site
npm install
```

Start the development server:

```bash
npm run dev
```

The frontend will be available at:

```
http://localhost:5173
```

---

## ✅ Verify Everything Is Running

You should have **3 terminals** running simultaneously:

| Terminal | Command | URL |
|----------|---------|-----|
| 1 | `ollama serve` | `http://localhost:11434` |
| 2 | `uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload` | `http://localhost:8000` |
| 3 | `npm run dev` (inside `app/Claim Verification Site`) | `http://localhost:5173` |

Open **http://localhost:5173** in your browser to access ClaimGuardAI.

---

## 📖 Usage

### Submit a Claim
1. Fill out the claim form on the dashboard (customer name, vehicle registration, damage description, photo upload).
2. Click **"Verify Claim"** to trigger the LangGraph verification pipeline.
3. Watch real-time status updates streamed via SSE as each node processes the claim.

### Policy Assistant (RAG Chatbot)
- Click the **floating chat bubble** (bottom-right corner) to open the Policy Assistant.
- Ask questions about insurance policies — answers are grounded in `insurance_policy_rag.docx`.
- Example queries:
  - *"Is a theft claim valid under an Own Damage policy?"*
  - *"What documents are needed for a flood claim?"*
  - *"What is the depreciation on plastic parts?"*

---

## 📁 Project Structure

```text
botinsurance/
├── app/
│   ├── Claim Verification Site/   # React + Vite frontend
│   │   ├── src/app/
│   │   │   ├── App.tsx            # Main application component
│   │   │   └── components/        # UI components (ClaimForm, PolicyQueries, etc.)
│   │   ├── package.json
│   │   └── vite.config.ts
│   ├── graph/
│   │   ├── nodes/                 # LangGraph nodes (VisionAnalyzer, VehicleValidator, etc.)
│   │   └── workflow.py            # Compiled StateGraph connecting all nodes
│   ├── models/
│   │   └── state.py               # TypedDict tracking state through the pipeline
│   ├── services/
│   │   ├── embedding_service.py   # BERT semantic similarity calculations
│   │   ├── rag_service.py         # DOCX indexing + Ollama LLM interface
│   │   └── vision_service.py      # Hugging Face ViT API integration
│   ├── utils/
│   │   └── logger.py              # Structured JSON and file logging
│   └── main.py                    # FastAPI application entrypoint
├── test/                          # Test cases and test runner
├── claim/                         # Upload folder for test images
├── insurance_claims_data.json     # Offline JSON database of claims/policies
├── insurance_policy_rag.docx      # Policy document (RAG knowledge base)
├── schema.sql                     # Database schema reference
├── requirements.txt               # Python dependencies
├── .env                           # Environment variables (HF_TOKEN)
└── README.md                      # This file
```

---

## 🛠️ Troubleshooting

| Issue | Solution |
|-------|----------|
| `Failed to connect to local Ollama instance` | Run `ollama serve` in a separate terminal |
| `Ollama model not found` | Run `ollama pull qwen3:8b` |
| Frontend shows blank page | Make sure `npm install` completed and `npm run dev` is running |
| `HF_TOKEN` rate limit errors | Add your free Hugging Face token to `.env` |
| Backend port already in use | Kill the process on port 8000 or use `--port 8001` |
| RAG returns empty results | Ensure `insurance_policy_rag.docx` exists in the project root |

---

## 📄 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/submit-claim` | Submit a new claim with form data + photo upload |
| `POST` | `/chat/stream` | Stream a RAG-powered policy Q&A response (SSE) |
| `GET`  | `/` | Serves the frontend or returns API status |

---

## License

This project is the property of the Motor Insurance Operations Team. Unauthorized reproduction is prohibited.
