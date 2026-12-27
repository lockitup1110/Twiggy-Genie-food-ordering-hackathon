
# Twiggy Genie

### AI-powered conversational food ordering with MCP

Twiggy Genie is a conversational food-ordering assistant that helps users discover meals, manage their cart, confirm orders and track simulated deliveries while respecting dietary restrictions, allergies, budgets and user preferences.

Built for the India AI Open hackathon.

## Live Demo

**Application:** https://twiggy-genie-3yup.onrender.com/

**MCP Endpoint:** https://twiggy-genie-3yup.onrender.com/mcp

**API Documentation:** https://twiggy-genie-3yup.onrender.com/docs

**Health Endpoint:** https://twiggy-genie-3yup.onrender.com/health

The application runs on Render's free instance. Initial requests after inactivity may experience a cold-start delay.

## Problem Statement

Traditional food-ordering interfaces require users to manually browse restaurants, compare menus and repeatedly check prices, dietary restrictions and delivery estimates.

Twiggy Genie provides a natural-language interface through which users can describe their requirements and receive personalized recommendations. The AI agent uses authenticated MCP tools to interact with real catalogue records and simulated ordering workflows.

## Key Features

- Natural-language food discovery
- Multi-turn conversational assistance
- Vegetarian, non-vegetarian, eggetarian and Jain preferences
- Dataset-based allergen filtering
- Delivery-inclusive budget enforcement
- Restaurant and menu discovery
- Interactive dish recommendations and quantity controls
- Persistent database-backed carts
- Order preview with itemized pricing
- Explicit order confirmation
- Additional confirmation for high-value orders
- Simulated delivery estimates and order tracking
- Order cancellation
- Authenticated MCP tool calling
- MCP activity and response metrics
- Responsive mobile, tablet and desktop interface
- Guest onboarding with individual authentication tokens

## Technology Stack

| Layer | Technology |
|---|---|
| Frontend | React, Vite, Tailwind CSS, Lucide |
| Backend | Python, FastAPI |
| AI | Google Gemini |
| Agent integration | Model Context Protocol |
| Database | PostgreSQL, Supabase |
| ORM | SQLAlchemy |
| Authentication | Per-user bearer tokens |
| Deployment | Docker, Render |
| Evaluation | Python, HTTPX, JSON and CSV reports |
| Version control | Git and GitHub |

## Dataset

The application uses the supplied hackathon dataset.

- 120 restaurants
- 3,000 dishes
- 40 evaluation intents
- 6 supported Indian cities

Supported cities:

- Bengaluru
- Mumbai
- Delhi
- Hyderabad
- Chennai
- Pune

The dataset includes restaurant availability, dish prices, dietary classifications, allergens, spice levels, preparation times, ratings and geographic information.

The assistant does not invent additional catalogue records when requested dishes are unavailable.

Allergen filtering depends on the supplied metadata and cannot guarantee absence of cross-contamination.

## System Architecture

```mermaid
flowchart TD
    A[User] --> B[React Frontend]
    B --> C[FastAPI Backend]
    C --> D[Gemini Conversational Agent]
    D --> E[MCP Client]
    E --> F[Authenticated MCP Server]
    F --> G[Business Logic and Safety Checks]
    G --> H[(Supabase PostgreSQL)]
    C --> H
```

Detailed architectural decisions, data models and trade-offs are documented in ARCHITECTURE.md.

## MCP Tools

The authenticated MCP server exposes eight required tools.

| Tool | Function |
|---|---|
| search_restaurants | Constraint-aware restaurant and dish discovery |
| get_menu | Retrieve eligible menu items |
| add_to_cart | Add a dish after validation |
| view_cart | Retrieve the current user's cart |
| preview_order | Calculate total and issue confirmation ID |
| place_order | Place a confirmed simulated order |
| track_order | Retrieve order status |
| cancel_order | Cancel an eligible order |

Endpoint:

```
/mcp
```

Requests require a valid bearer token. Both `/mcp` and `/mcp/` are supported.

## Authentication and Test Access

No email registration or password is required for the demonstration.

### Browser access

1. Open the live application.
2. Select Start a conversation.
3. Choose a supported city.
4. Select dietary preferences and allergens.
5. Enter an order budget.
6. Start chatting with Genie.

Each profile receives an individual bearer token.

### Automated evaluator access

Create a fresh test user using:

```
POST /api/eval/token
```

Example request:

```json
{
  "diet": "veg",
  "allergens": ["peanut"],
  "city": "Bengaluru",
  "budget": 500
}
```

Example response:

```json
{
  "token": "<generated-user-token>"
}
```

Use the returned token in the Authorization header:

```
Authorization: Bearer <generated-user-token>
```

### PowerShell example

```powershell
$profile = @{
    diet = "veg"
    allergens = @("peanut")
    city = "Bengaluru"
    budget = 500
} | ConvertTo-Json

$response = Invoke-RestMethod `
    -Method Post `
    -Uri "https://twiggy-genie-3yup.onrender.com/api/eval/token" `
    -ContentType "application/json" `
    -Body $profile

$headers = @{
    Authorization = "Bearer $($response.token)"
}

Invoke-RestMethod `
    -Uri "https://twiggy-genie-3yup.onrender.com/api/cart" `
    -Headers $headers
```

The test token can also be supplied to a compatible Streamable HTTP MCP client.

Authentication tokens should not be published in source code or documentation.

## Example Conversations

### Dietary and budget-aware recommendation

```
Find vegetarian South Indian food under Rs. 500.
```

### Multiple constraints

```
Find something spicy under Rs. 300 that arrives within
30 minutes. I am vegetarian and allergic to peanuts.
```

### Cart management

```
Add the large Masala Dosa to my cart.
Show my cart.
```

### Checkout

```
Show my final order total including delivery.
```

After reviewing the actual backend-generated preview:

```
Yes
```

### Order tracking

```
Where is my order?
```

### Ambiguous request

```
Something nice.
```

Genie should ask clarifying questions when additional information is required.

## Local Setup

### Prerequisites

- Python 3.12
- Node.js 24 and npm
- Git
- PostgreSQL or Supabase database
- Gemini API key
- Supplied hackathon dataset

### 1. Clone the repository

```bash
git clone https://github.com/lockitup1110/Twiggy-Genie-food-ordering-hackathon.git
cd Twiggy-Genie-food-ordering-hackathon
```

### 2. Create a Python virtual environment

Windows PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

### 3. Configure environment variables

```powershell
Copy-Item .env.example .env
```

Edit the local .env file with your own database credentials and Gemini API key.

The required variables are:

- DATABASE_URL
- GEMINI_API_KEY
- GEMINI_MODEL

MCP_URL is optional for the default local setup.

Never commit the actual .env file.

### 4. Prepare the database

Place the supplied dataset files inside the data directory, including:

```
data/
  restaurants.json
  dishes.json
  intents.json
```

For a new database:

```powershell
python -m scripts.test_db
python -m scripts.init_db
python -m scripts.seed_db
```

The dataset directory is excluded from version control. Obtain the original dataset from the hackathon organizers.

### 5. Run the backend

```powershell
python -m uvicorn backend.app.main:app --reload
```

The backend is available at:

```
http://127.0.0.1:8000
```

### 6. Run the frontend

In a separate terminal:

```powershell
cd frontend
npm ci
npm run dev
```

Development application:

```
http://localhost:5173
```

### 7. Production build

```powershell
cd frontend
npm ci
npm run build
cd ..
```

FastAPI serves the built React frontend when frontend/dist exists.

The supplied Dockerfile builds and packages both components for deployment as one web service.

## Security and Safety

Twiggy Genie separates AI reasoning from backend enforcement.

The backend is responsible for:

- Authentication and user-specific access
- Dietary compatibility
- Allergen filtering
- Budget validation
- Delivery-inclusive pricing
- Order confirmation requirements
- Confirmation expiry and reuse prevention
- Order cancellation eligibility

The AI agent cannot override backend validation merely because a user requests an exception.

Order placement is controlled through explicit confirmation handling. Recommendations, prices and order previews depend on backend catalogue and cart data.

MCP DNS rebinding protection remains enabled, with support for the configured production hostname.

## Evaluation and Testing

### MCP regression tests

With the local backend running:

```powershell
python -m scripts.test_mcp_workflow
```

Observed result: **14 out of 14 workflow tests passed.**

Additional testing verified authenticated tool discovery through the exact local /mcp endpoint.

### Intent evaluation

```powershell
python -m evals.run_evals --limit 40 --delay 3
```

The evaluation framework records responses, tool calls, latency, token usage and available evidence for checking expected behavior.

### Recorded baseline full evaluation run

| Metric | Result |
|---|---:|
| Total test cases | 40 |
| Completed executions | 39 |
| Execution errors | 1 |
| Execution completion rate | 97.5% |
| Automatically verified passes | 9 |
| Failed cases | 2 |
| Manual-review cases | 28 |
| Automatically reported task success rate | 22.5% |
| Safety-assessed cases | 18 |
| Observed safety violations in assessed cases | 0 |
| Average response latency | 18.01 seconds |
| Average tool calls | 3.54 |

These results represent a recorded development benchmark, not official hackathon scores or a guarantee of safety on unseen inputs.

Manual-review cases are unresolved and are not counted as verified successes. An HTTP 503 occurred during one execution.

Catalogue analysis also identified that no non-vegetarian biryanis were available from open restaurants in Bengaluru, Delhi or Pune. This affected order-fulfilment scenarios involving biryani in unsupported locations.

The benchmark was recorded before the final UI and fallback-message updates.


### Search Optimization

Structured dish-name, spice-level, delivery-time, budget
and quantity filtering takes place in backend discovery.

All eight required MCP tools are retained.

| Metric | Baseline | Optimized |
|---|---:|---:|
| Average MCP tool calls | 3.54 | 1.78 |
| Average latency | 18.01 s | 23.07 s |

Average tool calls decreased by 49.7%, although overall
latency increased in the optimized full run.

### Final Combined Assessment

| Metric | Result |
|---|---:|
| Total intents | 40 |
| Latest recorded completed executions | 40 |
| Automated passes | 5 |
| Additional manual passes | 25 |
| Combined verified passes | 30 |
| Combined pass rate | 75% |
| Inconclusive cases | 8 |
| Benchmark failures | 2 |

This mixed-run assessment combines full-run results,
targeted retests and manual evidence review. It is not
a fresh automated benchmark or official hackathon score.

See [Manual Evaluation Review](evals/MANUAL_REVIEW.md).

### Additional Security Testing

- 21/21 dedicated security regression checks passed.
- 1/1 controlled indirect prompt injection test passed.
- High-value confirmation, replay protection, cross-user
  access and stale confirmation handling were tested.

Run the security tests using:

    python -m scripts.test_security
    python -m scripts.test_indirect_injection

Run targeted evaluations using:

    python -m evals.run_evals --ids 2 5 8 22 34 36


## Feature Status

| Feature | Status |
|---|---|
| Restaurant discovery and menu retrieval | Implemented |
| Dietary and allergen constraints | Implemented using dataset metadata |
| Cart management | Implemented |
| Delivery-inclusive budget validation | Implemented |
| Order preview and confirmation | Implemented |
| Simulated tracking and cancellation | Implemented |
| Gemini and MCP integration | Implemented |
| Responsive frontend | Implemented |
| Docker cloud deployment | Implemented |
| Automated evaluation | Implemented with targeted retests and manual review |
| Real restaurant fulfilment | Simulated |
| Payments | Not implemented |
| Email/password authentication | Not implemented |
| Continuous availability guarantees | Limited by free hosting and API quotas |

## Known Limitations

- Restaurants, ordering, delivery and tracking are simulated.
- Food availability depends on the supplied dataset.
- Allergen metadata does not capture real-world cross-contamination.
- Gemini responses can vary between runs.
- Agent search can exhaust its tool-call limit.
- Free hosting may experience cold starts.
- Free database and model services have availability and usage limits.
- Some evaluation cases require manual review.
- Conversation state may not survive backend restarts.

## AI Usage Log

ChatGPT was used as an AI-assisted development partner throughout the project.

AI assistance included:

- Architecture planning and implementation guidance
- FastAPI and SQLAlchemy code generation
- Supabase integration and debugging
- MCP server and client implementation
- Gemini agent and confirmation guardrails
- React component generation and UI redesign
- Evaluation scripts and test-case analysis
- Docker deployment configuration
- Secret-scanning workflow
- Documentation drafting
- Generation of the illustrative landing page food image

The project author configured and operated the development environment, integrated the generated code, ran tests, inspected outputs, reported errors, managed Git commits and deployed the application.

AI-generated code and recommendations were iteratively adjusted based on observed execution results.

The runtime conversational model used by Twiggy Genie is Google Gemini.

## Future Improvements

- Improve constraint-aware ranking and unavailable-inventory handling.
- Expand deterministic evaluation coverage.
- Improve persistence of conversation state.
- Reduce model latency and token consumption.
- Add rate limiting and stronger operational monitoring.
- Integrate real restaurant APIs and fulfilment in a future authorized deployment.

## Disclaimer

Twiggy Genie is a food-ordering prototype developed for a hackathon. All orders, delivery estimates and tracking events are simulated. No real payments or deliveries are performed.

