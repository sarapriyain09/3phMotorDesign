# 3-Phase Induction Motor Design SaaS - Implementation Blueprint

**Version**: 1.0  
**Date**: 2026-01-16  
**Repository**: https://github.com/sarapriyain09/3phMotorDesign  
**Status**: Ready for Implementation

---

## Overview

This directory contains the **complete technical specification** for a professional SaaS application for 3-phase induction motor design and analysis.

### Product Features

**Two Operating Modes:**
- **Circuit Mode** (MVP): Users input equivalent circuit parameters → Get performance curves and reports
- **Design Mode** (Differentiator): Users input geometry/winding → Auto-derive circuit → Get performance + design checks

**Core Capabilities:**
- IEC 50/60 Hz induction motors (squirrel cage)
- Rated performance calculation
- Performance curves (torque-speed, current-speed, efficiency-load, PF-load)
- Professional PDF reports
- Design validation with warnings/errors
- Project management (save/load/export)
- Usage-based credit system with Stripe billing

---

## Files in This Blueprint

### 1. **schemas.py** - Data Models (Pydantic)
Complete versioned data models for the entire application:

- `Project` - Main project schema (v1.0, future-proof)
- `RatedSpec` - Common rated specifications (IEC/NEMA, 50/60 Hz)
- `CircuitModeInputs` - Equivalent circuit parameters
- `DesignModeInputs` - Geometry + winding + materials
- `RatedResults` - Performance results with loss breakdown
- `Curves` - All performance curves
- `Warning` - Validation warnings with severity levels
- `ValidationLimits` - Configurable limits for checks

**Key Features:**
- Full Pydantic validation (range checks, consistency checks)
- Mode-specific input validation
- Versioned schema (schema_version: "1.0")
- Examples included in docstrings

---

### 2. **api_schemas.py** - API Request/Response Models
Pydantic models for all API endpoints:

**Solve:**
- `SolveRequest` / `SolveResponse`

**Curves:**
- `TorqueSpeedRequest` / `TorqueSpeedResponse`
- `CurrentSpeedRequest` / `CurrentSpeedResponse`
- `EfficiencyLoadRequest` / `EfficiencyLoadResponse`

**Reports:**
- `ReportRequest` / `ReportResponse`

**Projects:**
- `ProjectCreateRequest` / `ProjectUpdateRequest` / `ProjectResponse`

**Auth & Billing:**
- `UserRegisterRequest` / `UserLoginRequest` / `TokenResponse`
- `CheckoutSessionRequest` / `SubscriptionStatusResponse`

**Usage:**
- `UsageStatsResponse`

---

### 3. **api_specification.py** - OpenAPI 3.0 Spec
Complete REST API specification:

**Endpoints (15 total):**
```
Auth:
  POST   /auth/register
  POST   /auth/login
  GET    /auth/me

Solve & Curves:
  POST   /solve
  POST   /curves/torque-speed
  POST   /curves/current-speed
  POST   /curves/efficiency-load

Reports:
  POST   /reports/pdf

Projects:
  GET    /projects
  POST   /projects
  GET    /projects/{id}
  PUT    /projects/{id}
  DELETE /projects/{id}
  GET    /projects/{id}/export

Usage & Billing:
  GET    /usage
  GET    /billing/plans
  POST   /billing/checkout
  GET    /billing/subscription
  POST   /billing/webhook

Presets:
  GET    /presets
```

**Includes:**
- Error codes reference (20+ codes)
- Credit costs per endpoint
- Subscription plans (Free/Pro/Enterprise)
- Rate limiting rules
- Example workflows
- Security (Bearer JWT)

---

### 4. **database_schema.py** - PostgreSQL Schema
Complete database schema with SQLAlchemy models:

**Tables:**
- `users` - User accounts with auth
- `subscriptions` - Plan management + credits tracking
- `projects` - Motor designs (JSONB storage for flexibility)
- `usage_events` - API usage for analytics + billing
- `stripe_events` - Webhook idempotency
- `presets` - Standard frames/materials library
- `audit_log` - Compliance and debugging

**Features:**
- Proper indexes (GIN for JSONB, composite indexes for queries)
- Foreign keys with CASCADE
- Triggers for auto-updating timestamps
- Views for common queries
- Stored procedures for credits management
- Soft delete support
- Ready for partitioning (usage_events by month)

**Includes:**
- DDL SQL (ready to run)
- SQLAlchemy ORM models
- Migration notes (Alembic setup)
- Scaling considerations

---

### 5. **validation_rules.py** - Validation Framework
Complete validation system with configurable limits:

**Validation Categories (15 rules total):**

**Current Checks:**
- Starting current too high/low
- Current density (Design Mode)

**Torque Checks:**
- Starting torque too low
- Pull-out torque insufficient

**Efficiency Checks:**
- Efficiency below target
- Power factor too low
- Rated slip too high

**Design Checks (Design Mode):**
- Tooth flux density too high
- Yoke flux density too high
- Fill factor too high
- Airgap too small

**Sanity Checks:**
- Negative losses
- Unrealistic Xm/Xl ratio

**Features:**
- `MotorValidator` class with all check methods
- Severity levels: INFO / WARNING / ERROR
- Health score calculation (0-100)
- Three limit presets:
  - `GENERAL_PURPOSE` (default)
  - `HIGH_EFFICIENCY` (strict)
  - `LOW_STARTING_CURRENT` (grid-friendly)
- Configurable limits via `ValidationLimits`

---

## Tech Stack Recommendation

### Backend
- **FastAPI** (Python 3.10+)
- **Pydantic** v2 (already defined)
- **SQLAlchemy** 2.0 (async)
- **PostgreSQL** 14+
- **Alembic** (migrations)
- **Passlib + bcrypt** (auth)
- **Python-Jose** (JWT)
- **Stripe Python SDK**
- **ReportLab** or **WeasyPrint** (PDF generation)

### Frontend
- **Next.js 14** (App Router)
- **TypeScript**
- **TailwindCSS** + **shadcn/ui**
- **React Hook Form** + **Zod** (validation)
- **TanStack Query** (API calls)
- **Recharts** (curves visualization)

### Infrastructure
- **Docker** + **docker-compose** (local dev)
- **PostgreSQL** (primary DB)
- **Redis** (optional: rate limiting, caching)
- **S3/R2** (PDF storage, optional project JSON backup)
- **Stripe** (billing)

---

## Data Flow Architecture

### Circuit Mode Workflow
```
User Input → API → Validate → Solve (circuit.py) → Generate Curves → Run Validation → Return Results
                                                                                           ↓
                                                                            Save to DB (optional)
```

### Design Mode Workflow
```
User Input (geometry/winding) → API → Validate → Derive Circuit (equivalents.py) → Solve → Curves → Validation
                                                                                                        ↓
                                                                                         Return Results + Derived Circuit
```

### Report Generation
```
Project (from DB or request) → Render Template → Generate PDF (ReportLab) → Upload to S3 → Return URL
```

---

## Credit System

**Costs:**
- Solve: **1 credit**
- Each curve: **1 credit**
- PDF report: **2 credits**

**Plans:**
| Plan       | Price/mo | Credits | Projects | Features                                    |
|------------|----------|---------|----------|---------------------------------------------|
| Free       | $0       | 10      | 3        | Basic solve, torque curve, JSON export      |
| Pro        | $49      | 200     | 100      | Full curves, PDF, Design Mode, priority     |
| Enterprise | $299     | ∞       | ∞        | API access, team, custom branding, SLA      |

**Implementation:**
- Track usage in `usage_events` table
- Reset credits monthly (cron job calling `reset_monthly_credits()`)
- Check credits before operation (`check_credits(user_id, credits_needed)`)
- Consume on success (`consume_credits(user_id, credits)`)

---

## Validation System

**Run after every solve:**

```python
from validation_rules import MotorValidator, LimitPresets

validator = MotorValidator(limits=LimitPresets.HIGH_EFFICIENCY)
warnings = validator.validate(results, inputs, mode="circuit")

# Get health score
score = validator.get_health_score()  # 0-100

# Check for blocking errors
if validator.has_errors():
    # Don't allow report generation
    raise ValidationError("Critical design errors present")
```

**Return warnings in `SolveResponse`:**
```json
{
  "success": true,
  "results": {...},
  "warnings": [
    {
      "code": "START_CURRENT_HIGH",
      "severity": "warning",
      "message": "Starting current (6.1 x In) exceeds limit (5.5 x In)",
      "value": 6.1,
      "limit": 5.5,
      "units": "x In"
    }
  ]
}
```

---

## Implementation Checklist

### Phase 1: Backend Core (Week 1-2)
- [ ] Setup FastAPI project structure
- [ ] Implement Pydantic schemas (already defined)
- [ ] Setup PostgreSQL + Alembic migrations
- [ ] Implement auth (JWT + bcrypt)
- [ ] Create `/solve` endpoint (Circuit Mode only)
- [ ] Implement basic validation
- [ ] Unit tests for solver

### Phase 2: Curves & Validation (Week 3)
- [ ] Implement curve generation endpoints
- [ ] Complete validation framework
- [ ] Add health score calculation
- [ ] Integration tests

### Phase 3: Projects & Reports (Week 4)
- [ ] Project CRUD endpoints
- [ ] PDF report generation
- [ ] S3 integration (optional)
- [ ] Export/import JSON

### Phase 4: Billing (Week 5)
- [ ] Stripe integration (checkout, webhooks)
- [ ] Credit tracking
- [ ] Usage statistics endpoint
- [ ] Monthly reset cron job

### Phase 5: Frontend (Week 6-8)
- [ ] Next.js setup
- [ ] Wizard UI (5 steps)
- [ ] Charts (Recharts)
- [ ] Project dashboard
- [ ] Auth flow
- [ ] Billing UI

### Phase 6: Design Mode (Week 9-10)
- [ ] Geometry input validation
- [ ] Equivalent circuit derivation
- [ ] Design-specific checks
- [ ] UI for Design Mode

### Phase 7: Polish & Launch (Week 11-12)
- [ ] Error handling
- [ ] Loading states
- [ ] Email verification
- [ ] Documentation
- [ ] Landing page
- [ ] Deploy to production

---

## Next Steps

### To Start Implementation:

1. **Answer these questions:**
   - Python version? (Recommended: 3.11)
   - Async SQLAlchemy or sync? (Recommended: async)
   - PDF library? (Recommended: WeasyPrint for HTML→PDF)
   - Frontend framework confirmed? (Recommended: Next.js 14)

2. **I can generate:**
   - Complete FastAPI backend structure (ready to run)
   - Next.js frontend structure (TypeScript)
   - Docker compose for local dev
   - Alembic migrations
   - Example calculation engine stubs
   - CI/CD configuration

3. **Or keep refining:**
   - Add more validation rules?
   - Define preset library structure?
   - Create specific UI mockups?
   - Define team/workspace features?

---

## Files Summary

| File                       | Lines | Purpose                                      |
|----------------------------|-------|----------------------------------------------|
| schemas.py                 | ~650  | Core Pydantic data models                    |
| api_schemas.py             | ~450  | API request/response models                  |
| api_specification.py       | ~550  | OpenAPI spec + error codes + plans           |
| database_schema.py         | ~600  | SQL schema + ORM models + migrations         |
| validation_rules.py        | ~650  | Validation framework + checks + limits       |
| **TOTAL**                  | ~2900 | **Complete implementation blueprint**        |

---

## Documentation Quality

**All files include:**
- ✅ Type hints (100% coverage)
- ✅ Docstrings
- ✅ Validation logic
- ✅ Examples
- ✅ Comments explaining design decisions
- ✅ Ready-to-run code (except calculation engine)

**What's NOT included (needs implementation):**
- Actual motor calculation engine (`motorcore/`)
- Frontend React components
- Docker configuration
- Deployment scripts

---

**Status**: ✅ Blueprint complete and ready for implementation

Choose next step:
- **Option A**: Start building (generate FastAPI + Next.js skeleton)
- **Option B**: Refine specification further
- **Option C**: Focus on calculation engine design

Let me know how you want to proceed!
