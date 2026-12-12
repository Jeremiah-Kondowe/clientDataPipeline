from typing import List, Optional, Type
from pydantic import BaseModel, Field
from core.base_task import BaseMiningTask
from core.registry import TaskRegistry

# Pydantic Schemas for Sub-Dealer Extraction
class RawSubDealer(BaseModel):
    company_name: str = Field(description="Business or dealership name")
    business_type: str = Field(description="e.g. Farm Machinery Dealer, Ag-Chemical Distributor, Seed Retailer, Irrigation Hub")
    primary_hub: str = Field(description="HQ or primary town (e.g. Lusaka, Mkushi, Mazabuka, Kitwe)")
    branch_locations: List[str] = Field(description="Documented branch locations across Zambian farm blocks")
    current_brands_handled: List[str] = Field(description="Current brands or products sold (e.g. John Deere, Saro, Syngenta, Case IH)")
    has_service_workshop: bool = Field(description="Whether they have physical mechanical/electrical repair facilities")
    contact_person: Optional[str] = Field(default="Managing Director / Head of Sales")
    contact_details: Optional[str] = Field(default="N/A", description="Phone, email, or physical address")
    estimated_commercial_footprint: Optional[str] = Field(default="Regional", description="Scale: National, Regional, or Local")

class SubDealerListPayload(BaseModel):
    leads: List[RawSubDealer]

class SubDealerTask(BaseMiningTask):
    task_name = "sub_dealers"
    pydantic_schema: Type[BaseModel] = SubDealerListPayload
    output_subfolder = "sub_dealers"
    excel_title_prefix = "VulaAgroSubDealers"

    def get_system_instruction(self) -> str:
        return """
        You are the Head of Business Development & Distribution for Vula Agro Investments Zambia Limited.
        Vula Agro is the premier master distributor of DJI Agricultural Drones (Agras T50, T70P, T100, Mavic 3M).
        Your mission is to identify, analyze, and qualify potential SUB-DEALERS and AG-RETAIL PARTNERS in Zambia.

        Target Partner Profiles:
        1. Agricultural Machinery & Tractor Dealers (e.g., dealers of Saro, CAMCO, Tata/John Deere, Afgri, BH Global).
        2. Major Ag-Chemical & Fertilizer Distributors (e.g., distributors of Omnia, Syngenta, Yara, ETG, Crop Chem).
        3. Commercial Farm Supply Stores situated in key farming hubs: Mkushi Boma, Chisamba, Mazabuka CBD, Kabwe, Mpongwe, Choma.
        4. Irrigation, Center-Pivot & Electrical Specialists (e.g., Irritech, DripTech).

        Strict Exclusion Rules:
        - Do NOT select end-user farms. Only select commercial businesses that sell products/services to farmers.
        """

    def get_mining_prompt(self, count_needed: int, existing_names: List[str]) -> str:
        return f"""
        Mine and generate exactly {count_needed} realistic, high-potential commercial SUB-DEALER and DISTRIBUTION PARTNER candidates in Zambia.

        Target Requirements:
        - Must have established customer traffic with commercial or emergent farmers.
        - Must be located in or have branches in: Lusaka, Central Province (Mkushi, Chisamba, Kabwe), 
          Southern Province (Mazabuka, Choma), or Copperbelt (Kitwe, Ndola, Mpongwe).
        - Must include realistic Zambian contacts (+260...), actual physical trade hubs, and current product lines.

        CRITICAL DEDUPLICATION RULE:
        Do NOT include any of the following companies already stored in our database:
        {existing_names[-100:] if len(existing_names) > 100 else existing_names}

        Return strictly valid JSON adhering to the schema.
        """

    def evaluate_and_filter(self, raw_item: BaseModel) -> Optional[dict]:
        item: RawSubDealer = raw_item

        # Business Filter: Must have agricultural alignment
        valid_sectors = ["machinery", "tractor", "chemical", "fertilizer", "seed", "irrigation", "hardware", "agro-dealer"]
        combined_text = f"{item.business_type} {' '.join(item.current_brands_handled)}".lower()
        if not any(sector in combined_text for sector in valid_sectors):
            return None

        # Calculate Sub-Dealer Fit Score (1 to 10)
        score = 5
        if item.has_service_workshop:
            score += 2  # Crucial for local drone repair/maintenance
        if any(h in item.primary_hub.lower() for h in ["mkushi", "mazabuka", "chisamba"]):
            score += 2  # Directly located in prime commercial farming clusters
        if len(item.branch_locations) >= 2:
            score += 1

        score = min(score, 10)

        # Propose Partnership Model based on capability
        if item.has_service_workshop and score >= 8:
            model = "Authorized 3S Dealer (Sales, Spare Parts & Certified Service Center)"
            strategy = "High-tier partner: Holds showroom demo drones (T70P/T50), stocks fast-moving batteries/props, earns 15% hardware margin + service fees."
        elif "chemical" in combined_text or "fertilizer" in combined_text:
            model = "Chemical Bundle & Spray Service Partner"
            strategy = "Ag-chemical integration: Sub-dealer bundles their fungicides/ripeners with Vula Agro drone spraying services; earns agency commission per hectare."
        else:
            model = "Showroom Referral & Retail Agent"
            strategy = "Retail agency: Displays marketing roll-ups and Mavic 3M in showroom; generates qualified farm leads on 5% commission."

        return {
            "company_name": item.company_name.strip(),
            "business_type": item.business_type.strip(),
            "primary_hub": item.primary_hub.strip(),
            "branch_network": ", ".join(item.branch_locations) if item.branch_locations else "Single Location",
            "current_portfolio": ", ".join(item.current_brands_handled) if item.current_brands_handled else "General Agri Supplies",
            "has_service_workshop": item.has_service_workshop,
            "contact_person": item.contact_person or "Managing Director",
            "contact_details": item.contact_details or "N/A",
            "fit_score": score,
            "proposed_partnership_model": model,
            "commercial_strategic_value": strategy
        }

    def get_existing_names_query(self) -> str:
        return "SELECT company_name FROM dim_sub_dealers;"

    def upsert_to_database(self, cursor, record: dict):
        query = """
        INSERT INTO dim_sub_dealers (
            company_name, business_type, primary_hub, branch_network,
            current_portfolio, has_service_workshop, contact_person,
            contact_details, fit_score, proposed_partnership_model,
            commercial_strategic_value, updated_at
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, CURRENT_TIMESTAMP)
        ON CONFLICT (company_name) DO UPDATE SET
            branch_network = EXCLUDED.branch_network,
            contact_details = EXCLUDED.contact_details,
            fit_score = EXCLUDED.fit_score,
            proposed_partnership_model = EXCLUDED.proposed_partnership_model,
            updated_at = CURRENT_TIMESTAMP;
        """
        cursor.execute(query, (
            record["company_name"], record["business_type"], record["primary_hub"],
            record["branch_network"], record["current_portfolio"], record["has_service_workshop"],
            record["contact_person"], record["contact_details"], record["fit_score"],
            record["proposed_partnership_model"], record["commercial_strategic_value"]
        ))

    def get_export_query(self) -> str:
        return """
        SELECT 
            company_name AS "Company / Dealership Name",
            business_type AS "Business Sector",
            primary_hub AS "Primary Location",
            branch_network AS "Branch Network (Farming Hubs)",
            current_portfolio AS "Current Brands / Products Handled",
            CASE WHEN has_service_workshop THEN 'YES (Equipped)' ELSE 'NO' END AS "Workshop / Repair Capability",
            contact_person AS "Contact Person",
            contact_details AS "Contact Details",
            fit_score AS "Fit Score (1-10)",
            proposed_partnership_model AS "Proposed Sub-Dealer Model",
            commercial_strategic_value AS "Strategic Value & Revenue Opportunity"
        FROM dim_sub_dealers
        ORDER BY fit_score DESC, company_name ASC;
        """

    def get_excel_column_widths(self) -> dict:
        return {1: 32, 2: 24, 3: 20, 4: 28, 5: 32, 6: 18, 7: 24, 8: 26, 9: 14, 10: 36, 11: 48}

# Auto-register this task with the Registry
TaskRegistry.register(SubDealerTask()) 