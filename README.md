
# Twiggy Genie

An MCP-powered AI food ordering platform.

## Project Overview

Built for the India AI Open - AI Engineer Build Round 2.

## Planned Components

- Twiggy Commerce API
- Authenticated MCP Server
- Genie AI Web Assistant
- Dietary and Allergen Guardrails
- Secure Order Confirmation
- Automated Evaluations

## Development Status

Project initialization in progress.

## AI Usage Log

ChatGPT: Assisted with project planning, architecture
discussion and initial development guidance.


# Twiggy Genie

### Your cravings. Your rules. Your Genie.

An AI-powered food ordering platform that connects conversational assistants to a simulated food commerce system using Model Context Protocol (MCP).

## Live Demo

- Frontend: https://twiggy-genie-psi-dusky.vercel.app
- Backend: https://twiggy-genie-w1nl.onrender.com
- API documentation: https://twiggy-genie-w1nl.onrender.com/docs
- MCP endpoint: https://twiggy-genie-w1nl.onrender.com/mcp

## Features

- Natural-language food discovery using Gemini AI.
- User registration, authentication and personalized profiles.
- Dietary, allergen and budget-based filtering.
- Restaurant discovery and menu browsing.
- Shopping cart and protected checkout.
- Explicit order confirmation.
- Additional confirmation for orders above INR 2,000.
- Simulated delivery tracking and cancellation.
- MCP activity traces, latency and token usage.
- Bearer-token authentication and user-level data isolation.

## Technology Stack

| Layer | Technology |
|---|---|
| Frontend | React, TypeScript, Vite |
| Backend | Python, FastAPI |
| Database | SQLite |
| AI | Gemini 3.5 Flash Lite |
| Protocol | MCP Streamable HTTP |
| Frontend Hosting | Vercel |
| Backend Hosting | Render |

## Dataset

The official Twiggy Genie competition dataset contains 120 restaurants, 3,000 dishes, six cities and 40 sample intents.

The application preserves original dataset identifiers and uses restaurant availability, dish preparation time, dietary classifications, allergens and prices.

## MCP Tools

| Tool | Purpose |
|---|---|
| search_restaurants | Discover compatible restaurants |
| get_menu | Retrieve suitable menu items |
| add_to_cart | Add, update or remove dishes |
| view_cart | Inspect cart contents |
| preview_order | Generate a temporary checkout confirmation |
| place_order | Place a confirmed simulated order |
| track_order | Retrieve delivery status |
| cancel_order | Cancel an eligible order |

## Local Setup

Requirements: Python 3.12, Node.js and a Gemini API key.

```bash
git clone https://github.com/24b01a05b5/twiggy-genie.git
cd twiggy-genie
python -m venv .venv
```

Activate the virtual environment and install dependencies:

```bash
pip install -r backend/requirements.txt
python download_dataset.py
```

Create a local `.env` file:

```env
GEMINI_API_KEY=your_api_key
GEMINI_MODEL=gemini-3.5-flash-lite
MCP_URL=http://127.0.0.1:8002/mcp
```

Start the backend:

```bash
python -m uvicorn backend.app.main:app --port 8000
```

If running MCP as a separate local service, start it in another terminal:

```bash
python -m uvicorn backend.app.mcp_server:app --port 8002
```

Start the frontend:

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173.

## Evaluation Authentication

Send a POST request to `/api/eval/token`:

```json
{
  "diet": "veg",
  "allergens": ["peanut"],
  "city": "Hyderabad",
  "budget": 500
}
```

Use the returned token in the MCP request header:

```text
Authorization: Bearer YOUR_TOKEN
```

## Safety and Security

Dietary restrictions, allergens and cart budgets are enforced by backend validation rather than relying solely on the language model.

Restaurant descriptions are treated as untrusted data. Order previews are temporary, user-specific and invalidated after cart changes. The web agent does not independently authorize order placement.

## Testing and Evaluation

Verified development results:

- Backend integration tests: 22 passed.
- Local MCP integration tests: 19 passed.
- Public MCP discovery: all eight required tools.
- Live AI recommendations and simulated order placement demonstrated.

Run the official sample intent evaluation:

```bash
python evaluate.py
```

Evaluation outputs are stored in `evaluation/results.json` and `evaluation/summary.json`. Natural-language task success requires review.

## Limitations

- All orders and deliveries are simulated.
- Render free-tier cold starts can increase latency.
- SQLite data may reset when the hosting instance is replaced.
- AI availability depends on Gemini API limits.
- Natural-language recommendation safety requires evaluation beyond cart validation.

## Architecture

See [ARCHITECTURE.md](ARCHITECTURE.md) for system design, data flow, authentication and safety mechanisms.

## AI Assistance

AI tools were used for development guidance, code generation, debugging and documentation. The implementation must be reviewed and understood by the project author.



## Final Validation and Reliability Report

### Functional testing

- Backend regression: 22 successful checks.
- MCP functionality: 25 successful checks.
- High-value order security: 5 successful checks.
- Cart security: 6 successful checks.
- Direct AI safety: 3 successful checks.
- Dataset injection resistance: 6 successful checks.
- Multi-turn conversation: verified.
- AI high-value preview: 20 meals totaling INR 6380,
  with additional confirmation required.

### Official Dataset Evaluation

| Metric | Baseline | Upgraded version |
|---|---:|---:|
| Intents attempted | 25 | 25 |
| Completed responses | 25 | 13 |
| API errors after retries | 0 | 12 |
| Observed cart violations | 0% | 0% |
| Average successful latency | 13.87s | 6.71s |
| Average tool calls | 3.24 | 3.31 |

Baseline provisional response-level task success: 80%.
The upgraded version has not received a complete semantic score.

The upgraded evaluation encountered Gemini HTTP 429
RESOURCE_EXHAUSTED errors. Both evaluation reports are preserved.
Rate-limit handling was updated to return HTTP 429.

### Known Limitations

- Gemini API quota limits affect availability.
- Free hosting may introduce cold-start delays.
- SQLite storage may reset on redeployment.
- Chat responses are not token-streamed.
- Evaluation covers first-turn responses and separate
  multi-turn and order lifecycle tests.
- Full end-to-end scoring across all 25 intents remains incomplete.
- Monetary inference cost has not been verified.
- Orders and delivery tracking are simulated.

