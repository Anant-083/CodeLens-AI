# 🔍 CodeLens-AI

Check the code quality and security of a public GitHub repository’s Python code. CodeLens-AI runs Ruff and Bandit, scores the results, and can explain the findings in plain language using Groq.

## 📸 Screenshots

![Analyze page](docs/images/home.png)

![Analysis report](docs/images/report.png)

![Analysis history](docs/images/history.png)

## ✨ Features

- Analyze a public repository from its GitHub URL
- Code quality checks with Ruff and security checks with Bandit
- Quality, security and overall scores with an A–F grade
- Optional AI explanations for up to 10 findings
- Analysis history stored in SQLite
- Comparison of two analyses of the same repository
- Web interface with light and dark mode

## 🛠️ Tech stack

| Layer | Tools |
| --- | --- |
| 🐍 Language | Python |
| ⚡ Backend | FastAPI, Uvicorn |
| 🧹 Code quality | Ruff |
| 🛡️ Security | Bandit |
| 🤖 AI | Groq API |
| 🗄️ Database | SQLite |
| 🎨 Frontend | HTML, CSS, JavaScript |
| 🧪 Testing | Pytest |

## 🚀 Getting started

Requires Python 3.10 or newer.

```bash
git clone https://github.com/Anant-083/CodeLens-AI.git
cd CodeLens-AI
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # Windows: copy .env.example .env
uvicorn backend.main:app --reload
```

Open <http://127.0.0.1:8000/app>. API docs are at <http://127.0.0.1:8000/docs>.

### AI explanations (optional)

Set these in `.env`:

```
GROQ_API_KEY=your_api_key
GROQ_MODEL=openai/gpt-oss-120b
```

Static analysis works without a key.

## 📊 How scoring works

| Score | Calculation |
| --- | --- |
| Quality | 100 − 2 per Ruff finding |
| Security | 100 − 15 (high), 7 (medium) or 3 (low) per Bandit finding |
| Overall | 40% quality + 60% security |

Grades: A (90+), B (80+), C (70+), D (60+), F (below 60). Scores never go below 0.

## 🔌 API

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | `/api/health` | Health check |
| POST | `/api/analyze` | Analyze a repository (`github_url`, `use_ai`) |
| GET | `/api/history` | List past analyses |
| GET | `/api/history/{id}` | Get one report |
| GET | `/api/compare/{first_id}/{second_id}` | Compare two analyses |

## 🧪 Tests

```bash
pytest tests
```

## ⚠️ Limits

- Public GitHub repositories and Python files only
- Maximum 20 MB download, 50 MB extracted and 2,000 files
- Analyzed code is not executed
- No user accounts, so history is shared by everyone using the same server
- Scores are based on finding counts, not repository size