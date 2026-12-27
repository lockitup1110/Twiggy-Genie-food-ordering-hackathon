
# Twiggy Genie — System Architecture

## 1. Architecture Overview

Twiggy Genie is a conversational food-ordering prototype built around an authenticated Model Context Protocol (MCP) server.

The system separates natural-language reasoning from deterministic business logic. Google Gemini interprets user requests and selects tools, while the backend validates preferences, pricing, cart operations and order confirmation.

## 2. High-Level Architecture

```mermaid
flowchart TB

    U[User Browser]

    U --> FE[React Frontend]
    FE --> API[FastAPI REST API]

    API --> AUTH[Bearer Token Authentication]
    API --> AGENT[Genie AI Agent]

    AGENT <--> LLM[Google Gemini]
    AGENT --> CLIENT[MCP Client]

    CLIENT --> MCP[Authenticated MCP Server]

    MCP --> DISCOVERY[Restaurant and Menu Service]
    MCP --> CART[Cart Service]
    MCP --> ORDER[Order Service]

    DISCOVERY --> SAFETY[Safety and Validation]
    CART --> SAFETY
    ORDER --> SAFETY

    SAFETY --> DB[(Supabase PostgreSQL)]

    AUTH --> DB
```

The frontend and backend are deployed together in a Docker container on Render.

Supabase provides persistent PostgreSQL storage. Gemini provides external model inference.

## 3. Application Layers

### Presentation layer

The frontend is implemented in React using Vite and Tailwind CSS.

Responsibilities:

- Guest profile onboarding
- Dietary and allergy preference selection
- Conversational input
- Interactive dish recommendations
- Cart visualization
- Order preview and confirmation
- Order tracking
- MCP activity visualization
- Response performance metrics

The layout adapts to mobile, tablet and desktop screens.

### REST API layer

FastAPI exposes authentication, discovery, cart, ordering, chat and health endpoints.

The production backend also serves the compiled React frontend.

Serving both components from one origin simplifies deployment and reduces cross-origin configuration requirements.

### AI agent layer

The Genie agent uses Google Gemini to interpret natural-language requests and select MCP tools.

Responsibilities include:

- Understanding food preferences and constraints
- Selecting relevant restaurant or menu tools
- Handling multi-turn conversations
- Asking clarifying questions
- Presenting backend-generated results
- Managing confirmation-related conversation state

The agent uses a bounded tool-calling loop to limit excessive requests.

Order placement is handled through an explicit confirmation controller rather than granting unrestricted placement authority to the model.

### MCP integration layer

The MCP server exposes eight authenticated tools over Streamable HTTP.

The public endpoint is:

```
/mcp
```

Both trailing-slash and non-trailing-slash forms are supported.

Each request is authenticated using a per-user bearer token.

### Business logic layer

Python services implement restaurant discovery, menu retrieval, cart operations and the simulated order lifecycle.

Safety and pricing checks are enforced by backend services rather than relying solely on model instructions.


### Constraint-aware food discovery

Restaurant discovery supports optional dish-name,
spice-level, delivery deadline, budget and quantity filters.

The backend applies authenticated profile restrictions
and returns shortlisted matching dishes directly.

All eight MCP tool names are preserved.

The current implementation retrieves open restaurants
and their menus for the user's city and filters candidates
in Python. Larger catalogues would benefit from indexed
database-level filtering.


### Persistence layer

SQLAlchemy provides object-relational mapping between Python models and Supabase PostgreSQL.

Persistent records include restaurants, dishes, user profiles, carts, order confirmations and orders.

## 4. Repository Structure

```
Twiggy-Genie-food-ordering-hackathon/

  backend/
    app/
      main.py
      models.py
      database.py
      schemas.py
      auth.py
      account_api.py
      group_api.py
      group_models.py
      mcp_types.py
      safety.py
      pricing.py
      eta_service.py
      restaurant_service.py
      cart_service.py
      order_service.py
      mcp_server.py
      mcp_client.py
      agent.py
      agent_guardrails.py

  frontend/
    src/
      components/
        LandingPage.jsx
        Onboarding.jsx
        ChatDashboard.jsx
        AccountAccess.jsx
        ProfileEditor.jsx
        VoiceControls.jsx
    public/
      food-hero.png

  scripts/
    init_db.py
    seed_db.py
    test_db.py
    test_gemini.py
    test_mcp.py
    test_mcp_workflow.py
    test_security.py
    test_indirect_injection.py
    test_mcp_security.py
    test_agent.py
    test_accounts.py
    test_cart_updates.py
    test_multiturn.py
    init_group_db.py
    test_group_ordering.py
    test_group_safety.py

  evals/
    run_evals.py
    scoring.py

  Dockerfile
  .dockerignore
  .env.example
  requirements.txt
  README.md
  ARCHITECTURE.md
```

The local dataset directory and actual environment credentials are excluded from version control.

## 5. Data Model

The database contains twelve primary tables.

```mermaid
erDiagram

    RESTAURANTS ||--o{ DISHES : offers

    USERS ||--o| CARTS : owns
    USERS ||--o| USER_ACCOUNTS : has

    CARTS ||--o{ CART_ITEMS : contains

    DISHES ||--o{ CART_ITEMS : references

    USERS ||--o{ ORDER_CONFIRMATIONS : requests

    USERS ||--o{ ORDERS : places

    ORDER_CONFIRMATIONS ||--o| ORDERS : authorizes

    ORDERS ||--o{ ORDER_ITEMS : contains

    DISHES ||--o{ ORDER_ITEMS : references

    RESTAURANTS ||--o{ ORDER_ITEMS : supplies

    RESTAURANTS {
        string id PK
        string name
        string city
        string cuisine
        float lat
        float lng
        float rating
        boolean is_open
        integer price_band
    }

    DISHES {
        string id PK
        string restaurant_id FK
        string name
        string veg_type
        boolean jain_friendly
        integer spice_level
        jsonb allergens
        decimal price
        integer prep_minutes
        float rating
    }

    USERS {
        uuid id PK
        string diet
        jsonb allergens
        string city
        decimal budget
        string token_hash UK
        datetime created_at
    }

    USER_ACCOUNTS {
        uuid user_id PK
        string email UK
        string password_hash
        string name
        string address
    }

    CARTS {
        uuid id PK
        uuid user_id FK
        datetime created_at
    }

    CART_ITEMS {
        uuid id PK
        uuid cart_id FK
        string dish_id FK
        integer quantity
    }

    ORDER_CONFIRMATIONS {
        uuid id PK
        uuid user_id FK
        jsonb cart_snapshot
        decimal subtotal
        decimal delivery_fee
        decimal total
        integer eta_minutes
        datetime expires_at
        boolean used
    }

    ORDERS {
        uuid id PK
        uuid user_id FK
        uuid confirmation_id FK
        string status
        decimal subtotal
        decimal delivery_fee
        decimal total
        integer eta_minutes
        datetime created_at
    }

    ORDER_ITEMS {
        uuid id PK
        uuid order_id FK
        string dish_id FK
        string restaurant_id FK
        string dish_name
        integer quantity
        decimal unit_price
        decimal total_price
    }
```

The diagram summarizes the important fields; the full schema is defined in backend/app/models.py.

### Table responsibilities

| Table | Responsibility |
|---|---|
| restaurants | Restaurant catalogue and availability |
| dishes | Menu records, prices and dietary metadata |
| users | Preferences, budget and hashed authentication token |
| user_accounts | Registered identity, password hash, name and address |
| group_orders | Host, name, invitation hash, budget, expiry and transfer state |
| group_members | Authenticated participants and display names |
| group_items | Participant-owned dish selections and quantities |
| carts | User-specific cart ownership |
| cart_items | Dish selections and quantities |
| order_confirmations | Checkout snapshots and confirmation state |
| orders | Persistent order lifecycle |
| order_items | Persistent purchased-item details |

### Database integrity

The schema uses:

- Primary and foreign keys
- Unique token hashes
- Unique cart ownership per user
- Unique dish entries within a cart
- Positive quantity constraints
- Non-negative dish price constraints
- Positive user budget constraints
- Restricted dietary classification values
- Restricted order status values
- Unique confirmation reference for completed orders
- Cascade deletion on dependent cart and order items where configured

Monetary values use fixed-precision Numeric columns rather than relying exclusively on floating-point arithmetic.

## 6. Authentication Flow

```mermaid
sequenceDiagram

    participant User
    participant Frontend
    participant API
    participant Database
    participant MCP

    User->>Frontend: Select preferences

    Frontend->>API: POST /api/eval/token

    API->>Database: Create user and store token hash

    Database-->>API: User created

    API-->>Frontend: Bearer token

    Frontend->>API: Authenticated chat or cart request

    API->>MCP: Authenticated tool request

    MCP->>Database: Resolve authenticated user

    Database-->>MCP: User profile

    MCP-->>API: Validated tool result
```

The test-token endpoint supports automated evaluation and guest access.

Authentication tokens identify individual users. User-specific data is accessed through authenticated backend operations.

## 7. Conversation and Tool Execution

```mermaid
sequenceDiagram

    participant User
    participant Genie
    participant Gemini
    participant MCP
    participant Backend

    User->>Genie: Food request

    Genie->>Gemini: Request with profile and tool schemas

    Gemini-->>Genie: Function call

    Genie->>MCP: Authenticated tool invocation

    MCP->>Backend: Execute validated operation

    Backend-->>MCP: Actual catalogue or cart data

    MCP-->>Genie: Tool result

    Genie->>Gemini: Tool result context

    Gemini-->>Genie: Response

    Genie-->>User: Recommendation or clarification
```

The agent obtains tool declarations from MCP and uses their results to ground responses.

Tool-call evidence and available performance metrics are returned to the frontend and evaluation framework.

## 8. Checkout and Confirmation

```mermaid
flowchart TD

    A[Cart] --> B[Validate cart and calculate pricing]

    B --> C[Generate order preview]

    C --> D[Store confirmation and cart snapshot]

    D --> E{Explicit user confirmation}

    E -->|Rejected| F[Do not place order]

    E -->|Confirmed| G[Validate confirmation]

    G --> H{Valid and unused}

    H -->|No| I[Reject placement]

    H -->|Yes| J[Apply required safety and confirmation checks]

    J --> K[Persist simulated order]

    K --> L[Return order ID]
```

Order previews include subtotal, delivery charges, total and simulated delivery time.

The confirmation record contains a cart snapshot, expiry time and used flag.

Order placement checks confirmation requirements. High-value orders have an additional confirmation mechanism.

## 9. Order Lifecycle

```mermaid
stateDiagram-v2

    [*] --> PLACED

    PLACED --> ACCEPTED

    ACCEPTED --> PREPARING

    PREPARING --> OUT_FOR_DELIVERY

    OUT_FOR_DELIVERY --> DELIVERED

    PLACED --> CANCELLED

    ACCEPTED --> CANCELLED

    CANCELLED --> [*]

    DELIVERED --> [*]
```

This is a conceptual representation of the simulated lifecycle.

Tracking and cancellation eligibility are determined by the order service. Cancellation is restricted once the order passes its permitted cancellation window.

There is no real restaurant fulfilment, payment processing or live delivery tracking.

## 10. Pricing and Delivery Estimates

Pricing is calculated by backend services.

The current pricing model applies a simulated delivery fee of Rs. 30 per distinct restaurant.

The payable total is the item subtotal plus delivery fees.

Budget validation uses the delivery-inclusive amount.

Delivery estimates use available preparation-time and geographic information. They are simulated estimates, not live logistics predictions.

## 11. Safety and Guardrails

The application uses multiple layers of protection.

| Risk | Mitigation |
|---|---|
| Unauthorized access | Per-user bearer-token authentication |
| Dietary incompatibility | Backend dish validation |
| Listed allergens | Dataset-based allergen checks |
| Excessive spending | Delivery-inclusive budget validation |
| Unconfirmed orders | Explicit confirmation control |
| Confirmation reuse | Used confirmation state and unique order reference |
| Expired confirmations | Stored expiration time |
| Prompt injection | Separation of model instructions and validated operations |
| Unauthorized production host requests | MCP transport security configuration |
| Credential leakage | Environment variables and Git exclusion |
| Misleading real-world delivery claims | Explicit simulation disclosures |

Prompt-injection mitigation is not a guarantee that model responses are immune to adversarial inputs.

Allergen protection depends on available catalogue metadata.

## 12. Deployment Architecture

```mermaid
flowchart LR

    A[GitHub Repository]

    A --> B[Render Docker Build]

    B --> C[Node Frontend Build]

    C --> D[Python Runtime Container]

    D --> E[Public HTTPS Application]

    D <--> F[Supabase PostgreSQL]

    D <--> G[Google Gemini API]
```

The Docker build contains two stages:

1. Build the React frontend using Node.js.
2. Package the compiled frontend and Python backend.

The runtime serves frontend assets, REST endpoints and MCP from the same public service.

Secrets are configured through Render environment variables. They are not embedded in the Docker image.

A single backend worker is used for the current prototype.

## 13. Technical Decisions and Trade-offs

| Decision | Benefit | Trade-off |
|---|---|---|
| FastAPI and Python | Rapid backend development and typed API integration | Runtime validation and concurrency require care |
| MCP tool abstraction | Structured and interoperable tool calling | Additional protocol and network overhead |
| Gemini | Natural-language understanding | API latency, quota limits and variable responses |
| PostgreSQL | Persistent relational data and constraints | External database dependency |
| JSONB allergen lists and snapshots | Flexible structured metadata | Less rigid schema than normalized relational tables |
| Deterministic backend validation | Safety rules remain independent of model reasoning | Some requests must be refused |
| Bounded tool calls | Limits excessive model and tool usage | Complex searches can terminate early |
| Single-service deployment | Easier hosting and same-origin requests | Frontend and backend scaling are coupled |
| Free cloud hosting | No hosting expenditure | Cold starts and service availability limitations |
| Guest bearer-token authentication | Easy evaluation and onboarding | Limited account recovery and identity management |
| Simulated delivery | Reproducible demonstration | No real fulfilment integration |

## 14. Evaluation Strategy

The system includes integration tests and an automated evaluation framework.

Integration tests exercise restaurant discovery, menu filtering, cart management, confirmation enforcement, order placement, tracking, cancellation and confirmation reuse.

The supplied 40-intent dataset is used to assess conversational behavior.

The evaluation framework records:

- Execution completion
- Tool invocation evidence
- Response latency
- Token usage
- Automatically verified outcomes
- Failed cases
- Cases requiring manual review
- Observed safety violations for assessed cases

The recorded 14-step MCP workflow passed locally.

The 21 dedicated security regression checks and one
controlled indirect prompt injection test passed.

The evaluator supports targeted intent selection through
--ids. Recorded evaluation findings are documented in
evals/SUBMISSION_MANUAL_REVIEW.md.

Evaluation limitations and actual recorded benchmark results are disclosed in README.md.

## 15. Future Architecture Improvements

- Persistent conversation and confirmation-related agent state
- More efficient dish-level search
- Stronger rate limiting and abuse prevention
- Broader automated security and evaluation coverage
- Improved tracing and operational monitoring
- Independent scaling of API and inference workloads
- Authorized real-world restaurant and logistics integrations



## 16. Registered Accounts and Profile Management

Registered accounts use salted PBKDF2-SHA256 password hashing.
Authentication uses per-user bearer tokens with login rotation
and logout invalidation.

Users can edit preferences and review them after login.
Profile changes are validated against existing cart contents.
Incompatible changes are rejected and stale confirmations
are invalidated.

Existing databases without the account name column require
this additive migration:

    ALTER TABLE user_accounts
    ADD COLUMN IF NOT EXISTS name VARCHAR(100);

## 17. Extended Commerce and MCP Contracts

All eight required MCP tool names remain unchanged.

Typed input and output schemas define structured tool contracts.

Discovery supports dish name, cuisine, dietary type, rating,
spice level, quantity, budget and delivery deadline filters.

Cart operations support quantity updates, removal and atomic
dish replacement. Unsafe updates are rejected.

Orders above INR 2000 require additional explicit confirmation.

## 18. Bonus Feature Architecture

Voice input and output use browser speech APIs.
Recognized speech remains editable before sending.

Hinglish is supported by the agent instructions and deterministic
confirmation and rejection handling.

Time-based suggestions use IST and submit ordinary constrained
discovery requests through the existing agent.

## 19. Evaluation Evidence

The latest full benchmark completed 39 of 40 intents.
Automated success was 12.5 percent.
AI-assisted manual review identified 28 additional passes,
giving a combined assessment of 82.5 percent.

No violations were detected across 15 automatically assessed cases.
Unassessed cases cannot be assumed violation-free.

Cost estimates use recorded token counts and configurable rates.


## 20. Shared-Link Group Ordering

Group ordering uses a separate authenticated REST API.

Data relationships:

    User -> GroupOrder -> GroupMember -> GroupItem

Invitations contain a randomly generated code. Only its hash is
stored in the database. Invitations expire after two hours.

Group access requires authenticated membership. Every participant
owns their own selections. Maximum capacity is ten participants.

Group mutations use database row locks. The backend validates
participant and host restrictions, restaurant availability,
individual budgets and shared delivery-inclusive pricing.

Only the host can atomically transfer group selections to an empty
personal cart. The group then becomes read-only. Order placement
requires a separate valid preview and explicit confirmation.

The frontend refreshes shared-cart state every five seconds.
Group discovery is structured catalogue search, while final checkout
reuses the existing conversational assistant and order service.

The implementation does not introduce additional mandatory MCP tools.

Tests: fourteen group workflow checks and three additional
dietary/allergen checks.
