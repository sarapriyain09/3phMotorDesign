"""
Database Schema for Motor Design SaaS
Version: 1.0
Date: 2026-01-16

PostgreSQL database schema with SQLAlchemy models.
Optimized for performance with proper indexes and foreign keys.
"""

# ============================================================================
# SQL SCHEMA (PostgreSQL DDL)
# ============================================================================

SQL_SCHEMA = """
-- ============================================================================
-- EXTENSIONS
-- ============================================================================

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";  -- For text search


-- ============================================================================
-- USERS TABLE
-- ============================================================================

CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(255),
    company VARCHAR(255),
    
    -- Account status
    email_verified BOOLEAN DEFAULT FALSE,
    is_active BOOLEAN DEFAULT TRUE,
    is_admin BOOLEAN DEFAULT FALSE,
    
    -- Timestamps
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    last_login_at TIMESTAMP WITH TIME ZONE,
    
    -- Metadata
    metadata JSONB DEFAULT '{}'::jsonb
);

CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_created_at ON users(created_at DESC);


-- ============================================================================
-- SUBSCRIPTIONS TABLE
-- ============================================================================

CREATE TABLE subscriptions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    
    -- Plan details
    plan_id VARCHAR(50) NOT NULL,  -- 'free', 'pro', 'enterprise'
    status VARCHAR(50) NOT NULL,   -- 'active', 'canceled', 'past_due', 'trialing'
    
    -- Stripe integration
    stripe_customer_id VARCHAR(255),
    stripe_subscription_id VARCHAR(255),
    
    -- Billing period
    current_period_start TIMESTAMP WITH TIME ZONE,
    current_period_end TIMESTAMP WITH TIME ZONE,
    cancel_at_period_end BOOLEAN DEFAULT FALSE,
    canceled_at TIMESTAMP WITH TIME ZONE,
    
    -- Credits
    credits_per_month INTEGER NOT NULL,
    credits_used_this_month INTEGER DEFAULT 0,
    
    -- Timestamps
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    
    CONSTRAINT unique_user_subscription UNIQUE(user_id)
);

CREATE INDEX idx_subscriptions_user_id ON subscriptions(user_id);
CREATE INDEX idx_subscriptions_stripe_customer ON subscriptions(stripe_customer_id);
CREATE INDEX idx_subscriptions_status ON subscriptions(status);


-- ============================================================================
-- PROJECTS TABLE
-- ============================================================================

CREATE TABLE projects (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    
    -- Project metadata
    name VARCHAR(200) NOT NULL,
    mode VARCHAR(20) NOT NULL,  -- 'circuit' or 'design'
    schema_version VARCHAR(20) DEFAULT '1.0',
    
    -- Full project data (versioned JSON)
    data JSONB NOT NULL,
    
    -- Quick access fields (denormalized for queries)
    power_kw DECIMAL(10, 2),
    voltage_v DECIMAL(10, 2),
    frequency_hz INTEGER,
    poles INTEGER,
    efficiency_pct DECIMAL(5, 2),
    
    -- Organization
    description TEXT,
    tags TEXT[],
    
    -- Timestamps
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    
    -- Soft delete
    deleted_at TIMESTAMP WITH TIME ZONE
);

CREATE INDEX idx_projects_user_id ON projects(user_id);
CREATE INDEX idx_projects_mode ON projects(mode);
CREATE INDEX idx_projects_created_at ON projects(created_at DESC);
CREATE INDEX idx_projects_power ON projects(power_kw);
CREATE INDEX idx_projects_tags ON projects USING GIN(tags);
CREATE INDEX idx_projects_data ON projects USING GIN(data);  -- JSONB index
CREATE INDEX idx_projects_deleted_at ON projects(deleted_at) WHERE deleted_at IS NULL;


-- ============================================================================
-- USAGE EVENTS TABLE
-- ============================================================================

CREATE TABLE usage_events (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    project_id UUID REFERENCES projects(id) ON DELETE SET NULL,
    
    -- Event details
    endpoint VARCHAR(255) NOT NULL,
    method VARCHAR(10) NOT NULL,  -- GET, POST, etc.
    
    -- Credits
    credits_used INTEGER NOT NULL DEFAULT 0,
    
    -- Performance tracking
    computation_time_ms DECIMAL(10, 2),
    response_code INTEGER,
    
    -- Request metadata
    ip_address INET,
    user_agent TEXT,
    
    -- Timestamp
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Partitioning by month recommended for high-volume SaaS
CREATE INDEX idx_usage_user_id ON usage_events(user_id);
CREATE INDEX idx_usage_created_at ON usage_events(created_at DESC);
CREATE INDEX idx_usage_endpoint ON usage_events(endpoint);
CREATE INDEX idx_usage_user_month ON usage_events(user_id, created_at DESC);


-- ============================================================================
-- STRIPE EVENTS TABLE (for webhook idempotency)
-- ============================================================================

CREATE TABLE stripe_events (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    stripe_event_id VARCHAR(255) NOT NULL UNIQUE,
    event_type VARCHAR(100) NOT NULL,
    
    -- Event data
    data JSONB NOT NULL,
    
    -- Processing status
    processed BOOLEAN DEFAULT FALSE,
    processed_at TIMESTAMP WITH TIME ZONE,
    error TEXT,
    
    -- Timestamp
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_stripe_events_event_id ON stripe_events(stripe_event_id);
CREATE INDEX idx_stripe_events_type ON stripe_events(event_type);
CREATE INDEX idx_stripe_events_processed ON stripe_events(processed);


-- ============================================================================
-- PRESETS TABLE (optional - for standard frames/materials library)
-- ============================================================================

CREATE TABLE presets (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    category VARCHAR(50) NOT NULL,  -- 'frame', 'material', 'slot_pole_combo'
    
    -- Preset data
    name VARCHAR(200) NOT NULL,
    code VARCHAR(100),
    data JSONB NOT NULL,
    
    -- Visibility
    is_public BOOLEAN DEFAULT TRUE,
    created_by UUID REFERENCES users(id) ON DELETE SET NULL,
    
    -- Timestamps
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_presets_category ON presets(category);
CREATE INDEX idx_presets_code ON presets(code);
CREATE INDEX idx_presets_public ON presets(is_public);


-- ============================================================================
-- AUDIT LOG TABLE (optional - for compliance/debugging)
-- ============================================================================

CREATE TABLE audit_log (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    
    -- Action details
    action VARCHAR(100) NOT NULL,  -- 'project_created', 'subscription_updated', etc.
    resource_type VARCHAR(50),     -- 'project', 'user', 'subscription'
    resource_id UUID,
    
    -- Changes
    old_data JSONB,
    new_data JSONB,
    
    -- Context
    ip_address INET,
    user_agent TEXT,
    
    -- Timestamp
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_audit_user_id ON audit_log(user_id);
CREATE INDEX idx_audit_action ON audit_log(action);
CREATE INDEX idx_audit_created_at ON audit_log(created_at DESC);


-- ============================================================================
-- TRIGGERS (for automatic updated_at)
-- ============================================================================

CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER update_users_updated_at BEFORE UPDATE ON users
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_subscriptions_updated_at BEFORE UPDATE ON subscriptions
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_projects_updated_at BEFORE UPDATE ON projects
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_presets_updated_at BEFORE UPDATE ON presets
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();


-- ============================================================================
-- VIEWS (for common queries)
-- ============================================================================

-- Active subscriptions with user info
CREATE VIEW active_subscriptions AS
SELECT 
    s.*,
    u.email,
    u.full_name,
    u.company,
    (s.credits_per_month - s.credits_used_this_month) AS credits_remaining
FROM subscriptions s
JOIN users u ON s.user_id = u.id
WHERE s.status = 'active' AND u.is_active = TRUE;


-- Monthly usage summary per user
CREATE VIEW monthly_usage_summary AS
SELECT 
    user_id,
    DATE_TRUNC('month', created_at) AS month,
    COUNT(*) AS total_requests,
    SUM(credits_used) AS total_credits,
    COUNT(DISTINCT endpoint) AS unique_endpoints,
    AVG(computation_time_ms) AS avg_computation_ms
FROM usage_events
GROUP BY user_id, DATE_TRUNC('month', created_at);


-- Project statistics per user
CREATE VIEW user_project_stats AS
SELECT 
    user_id,
    COUNT(*) AS total_projects,
    COUNT(*) FILTER (WHERE mode = 'circuit') AS circuit_projects,
    COUNT(*) FILTER (WHERE mode = 'design') AS design_projects,
    AVG(power_kw) AS avg_power_kw,
    MIN(created_at) AS first_project_date,
    MAX(updated_at) AS last_updated_date
FROM projects
WHERE deleted_at IS NULL
GROUP BY user_id;


-- ============================================================================
-- SAMPLE DATA (for development)
-- ============================================================================

-- Insert free plan for new users (called from application)
CREATE OR REPLACE FUNCTION create_free_subscription(p_user_id UUID)
RETURNS UUID AS $$
DECLARE
    v_subscription_id UUID;
BEGIN
    INSERT INTO subscriptions (
        user_id,
        plan_id,
        status,
        current_period_start,
        current_period_end,
        credits_per_month
    ) VALUES (
        p_user_id,
        'free',
        'active',
        NOW(),
        NOW() + INTERVAL '1 month',
        10  -- Free plan gets 10 credits/month
    )
    RETURNING id INTO v_subscription_id;
    
    RETURN v_subscription_id;
END;
$$ LANGUAGE plpgsql;


-- Reset monthly credits (run via cron on 1st of month)
CREATE OR REPLACE FUNCTION reset_monthly_credits()
RETURNS INTEGER AS $$
DECLARE
    v_count INTEGER;
BEGIN
    UPDATE subscriptions
    SET 
        credits_used_this_month = 0,
        current_period_start = current_period_end,
        current_period_end = current_period_end + INTERVAL '1 month'
    WHERE 
        status = 'active' AND
        current_period_end < NOW();
    
    GET DIAGNOSTICS v_count = ROW_COUNT;
    RETURN v_count;
END;
$$ LANGUAGE plpgsql;


-- Check credits before operation
CREATE OR REPLACE FUNCTION check_credits(p_user_id UUID, p_credits_needed INTEGER)
RETURNS BOOLEAN AS $$
DECLARE
    v_subscription RECORD;
BEGIN
    SELECT * INTO v_subscription
    FROM subscriptions
    WHERE user_id = p_user_id AND status = 'active';
    
    IF NOT FOUND THEN
        RETURN FALSE;
    END IF;
    
    -- Enterprise plan has unlimited credits (-1)
    IF v_subscription.credits_per_month = -1 THEN
        RETURN TRUE;
    END IF;
    
    -- Check if user has enough credits
    RETURN (v_subscription.credits_per_month - v_subscription.credits_used_this_month) >= p_credits_needed;
END;
$$ LANGUAGE plpgsql;


-- Consume credits
CREATE OR REPLACE FUNCTION consume_credits(p_user_id UUID, p_credits INTEGER)
RETURNS BOOLEAN AS $$
BEGIN
    UPDATE subscriptions
    SET credits_used_this_month = credits_used_this_month + p_credits
    WHERE user_id = p_user_id AND status = 'active';
    
    RETURN FOUND;
END;
$$ LANGUAGE plpgsql;
"""


# ============================================================================
# SQLAlchemy ORM Models (for Python backend)
# ============================================================================

SQLALCHEMY_MODELS = '''
"""
SQLAlchemy ORM models for Motor Design SaaS database.
"""

from sqlalchemy import (
    Column, String, Integer, Decimal, Boolean, DateTime, Text,
    ForeignKey, ARRAY, Index, func
)
from sqlalchemy.dialects.postgresql import UUID, JSONB, INET
from sqlalchemy.orm import relationship, declarative_base
from sqlalchemy.sql import func
import uuid
from datetime import datetime

Base = declarative_base()


class User(Base):
    """User account"""
    __tablename__ = "users"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String(255), nullable=False, unique=True, index=True)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(255))
    company = Column(String(255))
    
    # Account status
    email_verified = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)
    is_admin = Column(Boolean, default=False)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    last_login_at = Column(DateTime(timezone=True))
    
    # Metadata
    metadata = Column(JSONB, default={})
    
    # Relationships
    subscription = relationship("Subscription", back_populates="user", uselist=False)
    projects = relationship("Project", back_populates="user")
    usage_events = relationship("UsageEvent", back_populates="user")


class Subscription(Base):
    """User subscription plan"""
    __tablename__ = "subscriptions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), 
                    nullable=False, unique=True, index=True)
    
    # Plan details
    plan_id = Column(String(50), nullable=False)
    status = Column(String(50), nullable=False, index=True)
    
    # Stripe integration
    stripe_customer_id = Column(String(255), index=True)
    stripe_subscription_id = Column(String(255))
    
    # Billing period
    current_period_start = Column(DateTime(timezone=True))
    current_period_end = Column(DateTime(timezone=True))
    cancel_at_period_end = Column(Boolean, default=False)
    canceled_at = Column(DateTime(timezone=True))
    
    # Credits
    credits_per_month = Column(Integer, nullable=False)
    credits_used_this_month = Column(Integer, default=0)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    user = relationship("User", back_populates="subscription")
    
    @property
    def credits_remaining(self):
        """Calculate remaining credits"""
        if self.credits_per_month == -1:  # Unlimited
            return float(\'inf\')
        return max(0, self.credits_per_month - self.credits_used_this_month)


class Project(Base):
    """Motor design project"""
    __tablename__ = "projects"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), 
                    nullable=False, index=True)
    
    # Project metadata
    name = Column(String(200), nullable=False)
    mode = Column(String(20), nullable=False, index=True)
    schema_version = Column(String(20), default="1.0")
    
    # Full project data (JSONB)
    data = Column(JSONB, nullable=False)
    
    # Quick access fields (denormalized)
    power_kw = Column(Decimal(10, 2), index=True)
    voltage_v = Column(Decimal(10, 2))
    frequency_hz = Column(Integer)
    poles = Column(Integer)
    efficiency_pct = Column(Decimal(5, 2))
    
    # Organization
    description = Column(Text)
    tags = Column(ARRAY(Text))
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Soft delete
    deleted_at = Column(DateTime(timezone=True))
    
    # Relationships
    user = relationship("User", back_populates="projects")
    usage_events = relationship("UsageEvent", back_populates="project")
    
    # Indexes
    __table_args__ = (
        Index("idx_projects_data_gin", data, postgresql_using="gin"),
        Index("idx_projects_tags_gin", tags, postgresql_using="gin"),
    )


class UsageEvent(Base):
    """API usage event for credits tracking"""
    __tablename__ = "usage_events"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), 
                    nullable=False, index=True)
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id", ondelete="SET NULL"))
    
    # Event details
    endpoint = Column(String(255), nullable=False, index=True)
    method = Column(String(10), nullable=False)
    
    # Credits
    credits_used = Column(Integer, nullable=False, default=0)
    
    # Performance tracking
    computation_time_ms = Column(Decimal(10, 2))
    response_code = Column(Integer)
    
    # Request metadata
    ip_address = Column(INET)
    user_agent = Column(Text)
    
    # Timestamp
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    
    # Relationships
    user = relationship("User", back_populates="usage_events")
    project = relationship("Project", back_populates="usage_events")


class StripeEvent(Base):
    """Stripe webhook events (for idempotency)"""
    __tablename__ = "stripe_events"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    stripe_event_id = Column(String(255), nullable=False, unique=True, index=True)
    event_type = Column(String(100), nullable=False, index=True)
    
    # Event data
    data = Column(JSONB, nullable=False)
    
    # Processing status
    processed = Column(Boolean, default=False, index=True)
    processed_at = Column(DateTime(timezone=True))
    error = Column(Text)
    
    # Timestamp
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class Preset(Base):
    """Standard presets library (frames, materials, etc.)"""
    __tablename__ = "presets"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    category = Column(String(50), nullable=False, index=True)
    
    # Preset data
    name = Column(String(200), nullable=False)
    code = Column(String(100), index=True)
    data = Column(JSONB, nullable=False)
    
    # Visibility
    is_public = Column(Boolean, default=True, index=True)
    created_by = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"))
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class AuditLog(Base):
    """Audit log for compliance and debugging"""
    __tablename__ = "audit_log"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), index=True)
    
    # Action details
    action = Column(String(100), nullable=False, index=True)
    resource_type = Column(String(50))
    resource_id = Column(UUID(as_uuid=True))
    
    # Changes
    old_data = Column(JSONB)
    new_data = Column(JSONB)
    
    # Context
    ip_address = Column(INET)
    user_agent = Column(Text)
    
    # Timestamp
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
'''


# ============================================================================
# MIGRATION NOTES
# ============================================================================

MIGRATION_NOTES = """
# Database Migration Guide

## Initial Setup (Alembic)

1. Install dependencies:
   pip install alembic psycopg2-binary

2. Initialize Alembic:
   alembic init alembic

3. Configure alembic.ini:
   sqlalchemy.url = postgresql://user:password@localhost/motordesign

4. Create initial migration:
   alembic revision --autogenerate -m "Initial schema"

5. Apply migration:
   alembic upgrade head


## Index Strategy

**Critical indexes (created above):**
- users.email (UNIQUE) - for login
- projects.user_id - for listing user's projects
- projects.data (GIN) - for JSONB queries
- usage_events.user_id, created_at - for usage stats
- subscriptions.user_id (UNIQUE) - for checking credits

**Optional indexes (add if needed):**
- projects.name (text search with pg_trgm)
- usage_events partitioning by month (for high volume)


## Scaling Considerations

**If usage_events > 10M rows:**
- Partition by month: CREATE TABLE usage_events_YYYY_MM PARTITION OF usage_events
- Archive old events to cold storage

**If projects > 1M rows:**
- Consider moving full project JSON to object storage (S3/R2)
- Keep only metadata in PostgreSQL

**Connection pooling:**
- Use PgBouncer in production
- Max connections: 100 (adjust based on load)


## Backup Strategy

**Daily:**
- pg_dump full database
- Store in S3 with 30-day retention

**Real-time:**
- Enable WAL archiving for point-in-time recovery
- Replicate to standby server


## Performance Monitoring

Monitor these queries:
1. User login (users.email lookup)
2. Project list (projects WHERE user_id)
3. Credit check (subscriptions WHERE user_id)
4. Usage stats (usage_events aggregations)

Target: All queries < 50ms at p99
"""

if __name__ == "__main__":
    print("=== Database Schema Summary ===\n")
    print("Tables:")
    tables = [
        "users", "subscriptions", "projects", "usage_events",
        "stripe_events", "presets", "audit_log"
    ]
    for table in tables:
        print(f"  ✓ {table}")
    
    print("\nViews:")
    print("  ✓ active_subscriptions")
    print("  ✓ monthly_usage_summary")
    print("  ✓ user_project_stats")
    
    print("\nStored Procedures:")
    print("  ✓ create_free_subscription(user_id)")
    print("  ✓ reset_monthly_credits()")
    print("  ✓ check_credits(user_id, credits_needed)")
    print("  ✓ consume_credits(user_id, credits)")
    
    print("\n✓ Schema ready for implementation")
    print("  Run: psql -U postgres -d motordesign < schema.sql")
