-- Audit log for processed source files
CREATE TABLE IF NOT EXISTS source_audit_log (
    source_id SERIAL PRIMARY KEY,
    task_name VARCHAR(50) NOT NULL,
    source_name VARCHAR(255) NOT NULL,
    content_hash VARCHAR(64) UNIQUE NOT NULL,
    record_count INT DEFAULT 0,
    processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Table 1: Potential Sub-Dealers (Ag Machinery, Input Houses, Retailers)
CREATE TABLE IF NOT EXISTS dim_sub_dealers (
    dealer_id SERIAL PRIMARY KEY,
    company_name VARCHAR(255) UNIQUE NOT NULL,
    business_type VARCHAR(100) NOT NULL,         -- e.g. Tractor Dealer, Chemical House, Irrigation Hub
    primary_hub VARCHAR(100) NOT NULL,           -- e.g. Lusaka, Mkushi, Mazabuka, Kitwe
    branch_network TEXT,                         -- Documented physical branches in farm blocks
    current_portfolio TEXT,                      -- Brands currently sold (e.g. Saro, Syngenta, Case IH)
    has_service_workshop BOOLEAN DEFAULT FALSE,  -- In-house mechanical/repair capability
    contact_person VARCHAR(150),
    contact_details VARCHAR(255),
    fit_score INT NOT NULL,                      -- 1 to 10
    proposed_partnership_model VARCHAR(150),     -- e.g. 3S Dealership, Sales Agent, Consignment Spares
    commercial_strategic_value TEXT NOT NULL,    -- Why this partner fits Vula Agro
    outreach_status VARCHAR(50) DEFAULT 'Uncontacted',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Table 2: Target Commercial Farmers (>= 100 ha)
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

CREATE TABLE IF NOT EXISTS fact_pipeline_leads (
    lead_id SERIAL PRIMARY KEY,
    farm_id INT UNIQUE REFERENCES dim_farms(farm_id) ON DELETE CASCADE,
    cultivated_ha NUMERIC(10, 2) NOT NULL,
    crops_cultivated TEXT NOT NULL,
    priority_score INT NOT NULL,
    recommended_fleet VARCHAR(150) NOT NULL,
    annual_loss_saved_usd NUMERIC(12, 2) NOT NULL,
    operational_strategy TEXT NOT NULL,
    outreach_status VARCHAR(50) DEFAULT 'Uncontacted',
    last_evaluated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Table 3: Logistics & Dangerous Goods Partners (Batteries/Freight)
CREATE TABLE IF NOT EXISTS dim_logistics_partners (
    partner_id SERIAL PRIMARY KEY,
    company_name VARCHAR(255) UNIQUE NOT NULL,
    logistics_type VARCHAR(100) NOT NULL,        -- Bonded Haulier, Hazmat Carrier, Local Courier
    fleet_capacity TEXT,
    cross_border_routes TEXT,                    -- e.g. Lusaka-Lubumbashi, Durban-Lusaka, Lobito
    handles_dangerous_goods BOOLEAN DEFAULT FALSE,-- UN3480 Class 9 Li-ion battery cert
    contact_person VARCHAR(150),
    contact_details VARCHAR(255),
    fit_score INT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_subdealers_hub ON dim_sub_dealers(primary_hub);
CREATE INDEX IF NOT EXISTS idx_subdealers_score ON dim_sub_dealers(fit_score DESC);