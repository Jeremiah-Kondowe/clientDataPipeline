from database import DatabasePool

MIGRATION_SQL = """
-- Add structured contact columns to dim_farms
ALTER TABLE dim_farms ADD COLUMN IF NOT EXISTS phone_number VARCHAR(100);
ALTER TABLE dim_farms ADD COLUMN IF NOT EXISTS email_address VARCHAR(150);
ALTER TABLE dim_farms ADD COLUMN IF NOT EXISTS physical_address TEXT;

-- Add structured contact columns to dim_sub_dealers
ALTER TABLE dim_sub_dealers ADD COLUMN IF NOT EXISTS phone_number VARCHAR(100);
ALTER TABLE dim_sub_dealers ADD COLUMN IF NOT EXISTS email_address VARCHAR(150);
ALTER TABLE dim_sub_dealers ADD COLUMN IF NOT EXISTS physical_address TEXT;
"""

def apply_migration():
    print("Applying PostgreSQL schema migration for structured contacts...")
    DatabasePool.initialize()
    with DatabasePool.get_cursor(commit=True) as cur:
        cur.execute(MIGRATION_SQL)
    print("=" * 60)
    print("SUCCESS: Added phone_number, email_address, and physical_address columns!")
    print("=" * 60)
    DatabasePool.close_all()

if __name__ == "__main__":
    apply_migration()