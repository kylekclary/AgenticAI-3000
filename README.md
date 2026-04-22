# Retail Inventory AI Agent MVP Plan

## Goal
Build an MVP retail inventory-adjusting AI agent that:
- Captures trend signals from social media related to popular items
- Predicts SKU-level demand
- Makes real-time inventory adjustment decisions
- Stores operational data in Supabase PostgreSQL
- Uses FastMoss API as the initial trend data source
- Integrates Claude with GitHub via MCP server for AI-assisted development workflows

## MVP Scope (What We Build First)

### In Scope
- Trend ingestion pipeline from FastMoss API
- Trend normalization and storage in `trend_signals` table
- SKU demand forecasting service (daily + intra-day updates)
- Inventory adjustment decision engine (rule-based with forecast inputs)
- Supabase-backed data model for inventory + trends + decisions
- API endpoints and/or worker jobs for automation
- Basic monitoring and alerting for pipeline health

### Out of Scope (for MVP)
- Fully autonomous purchasing without human approval
- Multi-channel global optimization (all marketplaces at once)
- Complex deep learning models requiring massive historical data
- Full social scraping infrastructure (we start with FastMoss)

## Suggested System Architecture

1. **Ingestion Layer**
   - Scheduled job pulls trend data from FastMoss API
   - Parse fields such as product keywords, post velocity, engagement metrics, timestamps
   - Upsert into Supabase `trend_signals`

2. **Feature Layer**
   - Join trend signals with SKU metadata (category, brand, tags)
   - Generate features: trend momentum, acceleration, decay, sentiment proxy, relevance score
   - Persist engineered features for reproducibility

3. **Forecast Layer**
   - Predict SKU demand using:
     - Historical sales
     - Seasonality/day-of-week
     - Trend features from social signals
   - Store forecasts in `sku_forecasts`

4. **Decision Layer**
   - Translate forecast + stock position into actions:
     - Reorder now / hold / transfer stock / increase safety stock
   - Add guardrails: min/max reorder, supplier lead time, budget cap
   - Write decisions to `inventory_decisions`

5. **Execution + Review Layer**
   - Expose decisions in dashboard or API for human approval (recommended for MVP)
   - Capture decision outcomes for future model improvement

## Supabase PostgreSQL Schema (MVP)

### 1) `inventory_skus`
Primary SKU inventory table.

Recommended columns:
- `id` (uuid, pk)
- `sku_code` (text, unique, indexed)
- `product_name` (text)
- `category` (text, indexed)
- `brand` (text)
- `on_hand_qty` (integer)
- `reserved_qty` (integer)
- `reorder_point` (integer)
- `target_stock_days` (integer)
- `lead_time_days` (integer)
- `unit_cost` (numeric)
- `updated_at` (timestamptz, indexed)

### 2) `trend_signals`
Trend events/signals from FastMoss.

Recommended columns:
- `id` (uuid, pk)
- `source` (text) -- e.g. `fastmoss`
- `signal_time` (timestamptz, indexed)
- `keyword` (text, indexed)
- `platform` (text)
- `post_count` (integer)
- `engagement_score` (numeric)
- `velocity_score` (numeric)
- `momentum_score` (numeric)
- `raw_payload` (jsonb)
- `created_at` (timestamptz, default now())

### Helpful Additional Tables
- `sku_forecasts` (sku, timestamp, horizon, predicted_demand, model_version)
- `inventory_decisions` (sku, decision_type, quantity, confidence, rationale, status)
- `sales_history` (sku, datetime, qty_sold, channel)
- `sku_trend_mapping` (sku to keywords mapping table)

## Data Flow (End-to-End)
- FastMoss API -> ingestion worker -> `trend_signals`
- POS/ERP sales feed -> loader -> `sales_history`
- Feature job -> trend + sales join -> feature store/table
- Forecast job -> predictions -> `sku_forecasts`
- Decision job -> inventory actions -> `inventory_decisions`

## Development Plan by Phase

## Phase 0: Setup (Week 1)
- Initialize repo structure (`/ingestion`, `/forecasting`, `/decision-engine`, `/api`, `/db`)
- Set up Supabase project + migrations
- Create `.env` strategy for API keys and DB credentials
- Add CI checks (lint, test, typecheck)

Deliverable:
- Running local dev environment with DB connected

## Phase 1: Trend Ingestion MVP (Week 1-2)
- Implement FastMoss client wrapper
- Create scheduled fetch job (e.g., every 15-60 minutes)
- Normalize and upsert trend records
- Add retry logic and rate-limit handling

Deliverable:
- Reliable pipeline populating `trend_signals`

## Phase 2: Forecasting MVP (Week 2-3)
- Start with lightweight forecasting baseline:
  - Moving average + trend uplift factor
  - Optional model upgrade to XGBoost/LightGBM after baseline
- Train on historical sales + trend features
- Save forecast outputs by SKU and horizon

Deliverable:
- Daily SKU demand forecasts with measurable accuracy baseline

## Phase 3: Decision Engine MVP (Week 3-4)
- Implement initial policy:
  - If projected stockout risk > threshold, generate reorder suggestion
  - If trend surge detected, increase safety stock multiplier
- Add explainability field (`rationale`) for each recommendation
- Add manual approval flag before execution

Deliverable:
- Actionable, auditable inventory recommendations

## Phase 4: Real-Time Enhancements (Week 4+)
- Increase update frequency for high-velocity SKUs
- Add webhook/event-driven triggers where available
- Introduce drift and anomaly detection

Deliverable:
- Near real-time responsiveness for fast-moving products

## FastMoss API Usage Recommendations

For MVP, use FastMoss as the primary trend source and avoid building custom scrapers initially.

Best practices:
- Pull only fields needed for forecasting (keyword, timestamp, engagement/velocity metrics)
- Cache and deduplicate responses by source post ID / time window
- Use backoff and retries for API instability
- Create a raw landing table if schema may evolve
- Log API latency, error rates, and ingestion lag

Future scraping expansion (post-MVP):
- Add platform-specific connectors with a common `trend adapter` interface
- Keep adapters isolated so one source outage does not block pipeline

## Real-Time Inventory Decision Strategy (MVP Rules)

Use a hybrid approach:
- **Prediction-driven**: forecast next N days demand by SKU
- **Rule-guarded**: enforce min/max constraints and budget/lead-time limits
- **Human-in-the-loop**: require approval on high-cost decisions

Core decision signals:
- Stockout probability
- Days of inventory remaining
- Trend acceleration vs baseline
- Lead time risk

## Claude + GitHub MCP Server Integration

Objective:
Allow Claude to read/write GitHub context through MCP tooling for faster development and review workflows.

High-level steps:
1. Create a GitHub Personal Access Token (least privilege needed)
2. Configure GitHub MCP server with token and allowed repositories
3. Register MCP server in your AI tooling configuration
4. Verify operations:
   - Read issues/PRs
   - Create branches/PR summaries
   - Comment on PRs
5. Add safety controls:
   - Restrict write scopes in production repos
   - Use approval gates for destructive operations

Suggested permissions:
- Repository read/write only where required
- Pull requests, issues, and metadata scopes as needed
- Avoid broad org admin scopes

## Recommended Tech Stack
- **Language**: Python or TypeScript (pick one for speed; Python often fastest for forecasting)
- **Database**: Supabase PostgreSQL
- **Orchestration**: Cron + worker (upgrade to Prefect/Airflow later if needed)
- **Modeling**: pandas + scikit-learn / LightGBM
- **API**: FastAPI (Python) or Express/Nest (TypeScript)
- **Monitoring**: logs + metrics + alerting (start simple, then scale)

## Success Metrics (MVP)
- Forecast accuracy uplift vs baseline (e.g., MAPE improvement)
- Reduction in stockout events on high-trend SKUs
- Decision latency from signal ingestion to recommendation
- % of recommendations accepted by operators
- Data freshness SLA (e.g., trend data < 30 minutes old)

## Risks and Mitigations
- **Noisy trend signals** -> Use smoothing windows + relevance mapping per SKU
- **Cold start SKUs** -> Use category-level priors and fallback rules
- **API dependency risk** -> Add retries, caching, and failover placeholders
- **Over-ordering risk** -> Budget cap + max reorder guardrails + human approval

## Immediate Next Steps
1. Finalize Supabase schema and create migrations
2. Implement FastMoss ingestion worker with scheduled job
3. Build baseline forecasting notebook/service
4. Implement first-pass decision engine rules
5. Wire API endpoints/dashboard for reviewing decisions
6. Configure Claude + GitHub MCP and validate end-to-end workflow