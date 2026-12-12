from database import DatabasePool

DDL_STATEMENTS = """
-- 1. Source Audit Log (Prevents duplicate processing)
CREATE TABLE IF NOT EXISTS source_audit_log (
    source_id SERIAL PRIMARY KEY,
    task_name VARCHAR(50),
    source_name VARCHAR(255) NOT NULL,
    content_hash VARCHAR(64) UNIQUE NOT NULL,
    record_count INT DEFAULT 0,
    processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 2. Dimension: Farms
CREATE TABLE IF NOT EXISTS dim_farms (
    farm_id SERIAL PRIMARY KEY,
    farm_name VARCHAR(255) UNIQUE NOT NULL,
    cadastral_ref VARCHAR(100),
    district VARCHAR(100) NOT NULL,
    province VARCHAR(100) NOT NULL,
    contact_person VARCHAR(150),
    contact_details VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 3. Dimension: Crop Systems (The table that was missing)
CREATE TABLE IF NOT EXISTS dim_crop_systems (
    system_id SERIAL PRIMARY KEY,
    farm_id INT UNIQUE REFERENCES dim_farms(farm_id) ON DELETE CASCADE,
    crops_cultivated TEXT NOT NULL,
    irrigation_type VARCHAR(100),
    has_center_pivot BOOLEAN DEFAULT FALSE,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 4. Fact: Pipeline Leads
CREATE TABLE IF NOT EXISTS fact_pipeline_leads (
    lead_id SERIAL PRIMARY KEY,
    farm_id INT UNIQUE REFERENCES dim_farms(farm_id) ON DELETE CASCADE,
    cultivated_ha NUMERIC(10, 2) NOT NULL,
    priority_score INT NOT NULL,
    recommended_fleet VARCHAR(150) NOT NULL,
    annual_loss_saved_usd NUMERIC(12, 2) NOT NULL,
    operational_strategy TEXT NOT NULL,
    outreach_status VARCHAR(50) DEFAULT 'Uncontacted',
    last_evaluated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 5. Dimension: Sub-Dealers
CREATE TABLE IF NOT EXISTS dim_sub_dealers (
    dealer_id SERIAL PRIMARY KEY,
    company_name VARCHAR(255) UNIQUE NOT NULL,
    business_type VARCHAR(100) NOT NULL,
    primary_hub VARCHAR(100) NOT NULL,
    branch_network TEXT,
    current_portfolio TEXT,
    has_service_workshop BOOLEAN DEFAULT FALSE,
    contact_person VARCHAR(150),
    contact_details VARCHAR(255),
    fit_score INT NOT NULL,
    proposed_partnership_model VARCHAR(150),
    commercial_strategic_value TEXT NOT NULL,
    outreach_status VARCHAR(50) DEFAULT 'Uncontacted',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for Fast Querying
CREATE INDEX IF NOT EXISTS idx_dim_farms_name ON dim_farms(farm_name);
CREATE INDEX IF NOT EXISTS idx_dim_farms_district ON dim_farms(district);
CREATE INDEX IF NOT EXISTS idx_fact_leads_score ON fact_pipeline_leads(priority_score DESC);
CREATE INDEX IF NOT EXISTS idx_subdealers_hub ON dim_sub_dealers(primary_hub);
"""

def create_tables():
    print("Connecting to PostgreSQL to build missing tables...")
    DatabasePool.initialize()
    with DatabasePool.get_cursor(commit=True) as cur:
        cur.execute(DDL_STATEMENTS)
    print("=" * 60)
    print("SUCCESS! All PostgreSQL tables and indexes are created:")
    print(" - dim_farms")
    print(" - dim_crop_systems")
    print(" - fact_pipeline_leads")
    print(" - dim_sub_dealers")
    print(" - source_audit_log")
    print("=" * 60)
    DatabasePool.close_all()

if __name__ == "__main__":
    create_tables()
    