# Twiggy Genie — System Architecture

## 1. Architecture Overview

Twiggy Genie separates conversational intelligence, commerce operations and protocol-level interoperability.

```mermaid
flowchart TD
    U[User] --> F[React Web Application]
    F --> A[FastAPI Backend]
    A --> G[Gemini AI Agent]
    G --> M[MCP Client]
    E[External AI Assistant] --> M2[Public MCP Endpoint]
    M --> M2
    M2 --> B[Bearer Authentication]
    B --> T[Eight MCP Tools]
    T --> C[Commerce Services]
    A --> C
    C --> S[Deterministic Safety Guards]
    S --> D[(SQLite Database)]
    C --> R[Official Restaurant and Dish Dataset]
    C --> O[Order Lifecycle Simulator]
```

## 2. System Components

### Frontend

The React and TypeScript application provides authentication, conversational food discovery, profile management, restaurant browsing, cart management, protected checkout and delivery tracking.

It displays MCP activity, response latency and token usage to make agent behavior more transparent.

### Commerce Backend

FastAPI implements authentication, restaurant discovery, menu retrieval, cart operations, order previews, placement, tracking and cancellation.

Commerce logic is shared between REST endpoints and MCP tools to avoid inconsistent business rules.

### MCP Server

The MCP server exposes eight typed tools using Streamable HTTP.

The public endpoint is `/mcp`. Each authenticated request carries a bearer token identifying the current user.

Explicit host validation permits the deployed Render hostname while retaining DNS rebinding protection.

### AI Agent

Gemini interprets natural-language requests and selects appropriate MCP tools.

The agent communicates through an MCP client session rather than directly accessing database records.

Conversation history supports contextual follow-up requests.

## 3. Request Flow

```mermaid
sequenceDiagram
    participant U as User
    participant F as Frontend
    participant A as AI Agent
    participant M as MCP Server
    participant C as Commerce
    U->>F: Food request
    F->>A: Message and bearer token
    A->>M: Search restaurants
    M->>C: Validate profile and search
    C-->>M: Compatible options
    M-->>A: Structured tool result
    A-->>F: Recommendations and tool trace
    U->>F: Select food
    F->>A: Add and preview
    A->>M: Add to cart and preview order
    M-->>F: Via agent, confirmation details
    U->>F: Explicit confirmation
    F->>M: Via backend, place order
    M->>C: Validate confirmation and cart
    C-->>F: Via backend, simulated order
```

## 4. Data Model

| Entity | Purpose |
|---|---|
| Users | Identity, dietary preferences, allergens, city, budget and address |
| Tokens | Hashed authentication tokens and expiration |
| Cart Items | User-specific dish quantities |
| Order Previews | Cart snapshot, total, expiry and confirmation state |
| Orders | Order items, total, status and estimated delivery time |
| Restaurants | Official restaurant metadata |
| Dishes | Official menu, prices, allergens and dietary information |

Restaurant and dish identifiers are preserved from the competition dataset.

## 5. Safety and Trust Boundaries

| Risk | Implemented Control |
|---|---|
| Dietary conflicts | Deterministic dish validation |
| Allergen exposure | Allergen intersection checks |
| Excess spending | Backend cart budget enforcement |
| Unauthorized checkout | Explicit confirmation and temporary preview ID |
| High-value orders | Additional confirmation above INR 2,000 |
| Duplicate checkout | Used or invalidated confirmation IDs |
| Cross-user access | User-scoped database operations |
| Prompt injection | Restaurant descriptions excluded from agent-facing search results |
| Closed restaurants | Availability validation |
| Credential exposure | Environment variables and hashed stored credentials |
| DNS rebinding | Explicit MCP host allowlist |

The language model is not the final authority for commerce validation.

External MCP clients are expected to obtain genuine user approval before invoking order placement. The server validates confirmation parameters and preview state but cannot independently verify a human's intent.

## 6. Order Lifecycle

```mermaid
stateDiagram-v2
    [*] --> PLACED
    PLACED --> ACCEPTED
    ACCEPTED --> PREPARING
    PREPARING --> OUT_FOR_DELIVERY
    OUT_FOR_DELIVERY --> DELIVERED
    PLACED --> CANCELLED
    ACCEPTED --> CANCELLED
    DELIVERED --> [*]
    CANCELLED --> [*]
```

Delivery status is simulated using elapsed time. Estimated delivery combines preparation time and approximate geographic travel time.

## 7. Deployment Architecture

```mermaid
flowchart LR
    U[Browser] --> V[Vercel Frontend]
    V -->|HTTPS REST| R[Render FastAPI Service]
    X[External MCP Client] -->|HTTPS Bearer Token| R
    R --> M[MCP Transport]
    R --> G[Gemini API]
    R --> D[(SQLite)]
    R --> S[Official Dataset]
```

- Frontend: https://twiggy-genie-psi-dusky.vercel.app
- Backend: https://twiggy-genie-w1nl.onrender.com
- MCP: https://twiggy-genie-w1nl.onrender.com/mcp

## 8. Evaluation and Observability

The application records MCP tool names, execution durations, success indicators, model latency and token usage.

The evaluation script runs official sample intents using fresh evaluation identities and records responses, cart contents and observed constraint violations.

Natural-language task success requires semantic review rather than relying exclusively on keyword matching.

## 9. Engineering Trade-offs

SQLite was selected for implementation simplicity and rapid prototyping. The current free hosting environment does not guarantee durable database storage across instance replacement.

Render cold starts and external model API limits may affect response times.

Future improvements include persistent PostgreSQL storage, stronger rate limiting, server-sent event streaming, comprehensive semantic evaluation and independently verifiable approval mechanisms.

All commerce operations are simulated. No real payment or food delivery occurs.