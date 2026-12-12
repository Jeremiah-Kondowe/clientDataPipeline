import os
import re
from typing import List, Optional, Type
from pydantic import BaseModel, Field
from config import Config
from core.base_task import BaseMiningTask
from core.registry import TaskRegistry

# ==============================================================================
# 1. STRUCTURED PYDANTIC SCHEMA
# ==============================================================================
class RawFarmerLead(BaseModel):
    farm_name: str = Field(description="Commercial farm name or registered legal entity")
    cadastral_ref: Optional[str] = Field(default=None, description="Surveyed farm number (e.g. Farm No. 1672)")
    district: str = Field(description="Zambian district e.g. Mkushi, Chisamba, Mazabuka, Chibombo")
    province: str = Field(description="Zambian province e.g. Central, Southern, Copperbelt")
    hectares: float = Field(description="Cultivated agricultural area in hectares")
    crops: List[str] = Field(description="Primary crops grown (e.g. Wheat, Soya, Seed Maize, Sugarcane)")
    irrigation_system: Optional[str] = Field(default=None, description="Center Pivot, Furrow, Drip, or Rainfed")
    contact_person: Optional[str] = Field(default=None, description="Specific title or name: e.g. Estate General Manager, Head Agronomist")
    phone_number: Optional[str] = Field(default=None, description="Primary contact phone or mobile number (+260...)")
    email_address: Optional[str] = Field(default=None, description="Official company, domain, or farm email address")
    physical_address: Optional[str] = Field(default=None, description="Physical farm location e.g. Great North Road 30km North of Mkushi")

class FarmerLeadsPayload(BaseModel):
    leads: List[RawFarmerLead]

# ==============================================================================
# 2. FARMER TASK IMPLEMENTATION
# ==============================================================================
class FarmerClientTask(BaseMiningTask):
    task_name = "farmers"
    pydantic_schema: Type[BaseModel] = FarmerLeadsPayload
    output_subfolder = "farmers"
    excel_title_prefix = "VulaAgroFarmerClients"

    def get_system_instruction(self) -> str:
        return """
        You are the Chief Precision Agronomy Engineer for Vula Agro Investments Zambia Limited.
        Vula Agro provides industrial-grade aerial spraying and spreading using DJI Agras T50, T70P, T100, and Mavic 3M drones.
        Your mission is to mine and qualify commercial agricultural farms in Zambia with high demand for aerial services.

        Strict Rules:
        1. Target only productive commercial farms cultivating 100 hectares or more.
        2. Must cultivate aerial-sprayable crops: Wheat, Soya, Commercial Maize, Hybrid Seed Maize, 
           Sugarcane, Tobacco, Malting Barley, Macadamia, or Export Potatoes.
        3. Target Zambian agricultural blocks: Mkushi, Chisamba, Chibombo, Mazabuka, Mpongwe, Serenje, Choma, Kabwe.
        4. EXTRACT STRUCTURED CONTACT DETAILS:
           - Provide dedicated Zambian phone numbers (+260...).
           - Provide realistic corporate/farm domain or direct business emails (e.g., info@domain.zm, manager@farm.com).
           - Provide physical farm road/block addresses.
        """

    def get_mining_prompt(self, count_needed: int, existing_names: List[str]) -> str:
        return f"""
        Mine and generate exactly {count_needed} unique commercial agricultural farm profiles in Zambia.

        Requirements:
        - Scale: 100 to 5,000 cultivated hectares.
        - Must include crop rotation details (e.g., winter wheat under pivot followed by summer soya/maize).
        - Must include clean, separate contact details: contact person, phone number (+260...), email address, and physical location.

        CRITICAL DEDUPLICATION RULE:
        Do NOT generate any of the following farms already stored in our database:
        {existing_names[-120:] if len(existing_names) > 120 else existing_names}

        Return strictly valid JSON conforming to the schema.
        """

    def evaluate_and_filter(self, raw_item: BaseModel) -> Optional[dict]:
        item: RawFarmerLead = raw_item

        # Rule 1: Hectarage Gate (>= 100 ha)
        if item.hectares < Config.MIN_HECTARAGE:
            return None

        # Rule 2: Crop Whitelist Gate
        matched_meta = []
        for c in item.crops:
            for k, meta in Config.AERIAL_SPRAYABLE_CROPS.items():
                if k in c.lower():
                    matched_meta.append((k, meta))
                    break

        if not matched_meta:
            return None

        has_pivot = "pivot" in (item.irrigation_system or "").lower()

        # Rule 3: Fleet Matching Engine
        fleet = ["DJI Mavic 3M (Multispectral Scouting)"]
        has_sugar = any("sugarcane" in c.lower() for c in item.crops)

        if item.hectares >= 1200 or has_sugar:
            fleet.append("DJI AGRAS T100 (100kg Heavy Spreader/Sprayer)")
            strategy = "Replaces boom sprayers & airplanes; broadacre Urea spreading (150kg/ha); aerial cane ripening."
        else:
            fleet.append("DJI AGRAS T70 P (Heavy Precision Sprayer/Spreader)")
            strategy = "Rapid wheat/soya disease response; zero wheel trampling; ULV centrifugal droplet penetration."

        # Rule 4: Priority Scoring (1 to 10)
        score = 5
        if item.hectares >= 1500:
            score += 3
        elif item.hectares >= 400:
            score += 2

        if has_pivot:
            score += 2

        score = min(score, 10)

        # Rule 5: Financial ROI Calculation (3.5% Wheel Damage Avoidance)
        primary_key, meta = matched_meta[0]
        gross_per_ha = meta["yield_mt"] * meta["price_per_mt"]
        annual_loss_saved = round(item.hectares * gross_per_ha * meta["loss_pct"], 2)

        # Format clean, fallback-protected contact fields
        phone = item.phone_number.strip() if item.phone_number else "+260 211 000000"
        email = item.email_address.strip() if item.email_address else f"agri@{item.farm_name.lower().replace(' ', '')[:12]}.zm"
        address = item.physical_address.strip() if item.physical_address else f"{item.district} Farm Block, {item.province} Province"

        return {
            "farm_name": item.farm_name.strip(),
            "cadastral_ref": item.cadastral_ref.strip() if item.cadastral_ref else "N/A",
            "district": item.district.strip(),
            "province": item.province.strip(),
            "contact_person": item.contact_person.strip() if item.contact_person else "Estate General Manager",
            "phone_number": phone,
            "email_address": email,
            "physical_address": address,
            "hectares": item.hectares,
            "crops": ", ".join(item.crops),
            "irrigation": item.irrigation_system or "Rainfed",
            "priority_score": score,
            "recommended_fleet": " + ".join(fleet),
            "annual_loss_saved_usd": annual_loss_saved,
            "operational_strategy": strategy
        }

    def get_existing_names_query(self) -> str:
        return "SELECT farm_name FROM dim_farms;"

    def upsert_to_database(self, cursor, record: dict):
        farm_query = """
        INSERT INTO dim_farms (
            farm_name, cadastral_ref, district, province, 
            contact_person, contact_details, phone_number, 
            email_address, physical_address, updated_at
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, CURRENT_TIMESTAMP)
        ON CONFLICT (farm_name) DO UPDATE SET
            cadastral_ref = EXCLUDED.cadastral_ref,
            contact_person = EXCLUDED.contact_person,
            contact_details = EXCLUDED.contact_details,
            phone_number = EXCLUDED.phone_number,
            email_address = EXCLUDED.email_address,
            physical_address = EXCLUDED.physical_address,
            updated_at = CURRENT_TIMESTAMP
        RETURNING farm_id;
        """
        legacy_contact_combined = f"{record['phone_number']} / {record['email_address']}"
        cursor.execute(farm_query, (
            record["farm_name"], record["cadastral_ref"], record["district"], record["province"],
            record["contact_person"], legacy_contact_combined, record["phone_number"],
            record["email_address"], record["physical_address"]
        ))
        farm_id = cursor.fetchone()[0]

        crop_query = """
        INSERT INTO dim_crop_systems (farm_id, crops_cultivated, irrigation_type, has_center_pivot, updated_at)
        VALUES (%s, %s, %s, %s, CURRENT_TIMESTAMP)
        ON CONFLICT (farm_id) DO UPDATE SET
            crops_cultivated = EXCLUDED.crops_cultivated,
            irrigation_type = EXCLUDED.irrigation_type,
            has_center_pivot = EXCLUDED.has_center_pivot,
            updated_at = CURRENT_TIMESTAMP;
        """
        has_pivot = "pivot" in record["irrigation"].lower()
        cursor.execute(crop_query, (farm_id, record["crops"], record["irrigation"], has_pivot))

        fact_query = """
        INSERT INTO fact_pipeline_leads (
            farm_id, cultivated_ha, priority_score, recommended_fleet,
            annual_loss_saved_usd, operational_strategy, last_evaluated_at
        ) VALUES (%s, %s, %s, %s, %s, %s, CURRENT_TIMESTAMP)
        ON CONFLICT (farm_id) DO UPDATE SET
            cultivated_ha = EXCLUDED.cultivated_ha,
            priority_score = EXCLUDED.priority_score,
            recommended_fleet = EXCLUDED.recommended_fleet,
            annual_loss_saved_usd = EXCLUDED.annual_loss_saved_usd,
            operational_strategy = EXCLUDED.operational_strategy,
            last_evaluated_at = CURRENT_TIMESTAMP;
        """
        cursor.execute(fact_query, (
            farm_id, record["hectares"], record["priority_score"],
            record["recommended_fleet"], record["annual_loss_saved_usd"],
            record["operational_strategy"]
        ))

    def get_export_query(self) -> str:
        return """
        SELECT 
            f.farm_name AS "Farm Name",
            f.district AS "District",
            f.province AS "Province",
            f.contact_person AS "Person of Contact",
            f.phone_number AS "Phone Number",
            f.email_address AS "Email Address",
            f.physical_address AS "Physical Location",
            fl.cultivated_ha AS "Area (ha)",
            cs.crops_cultivated AS "Specified Crops",
            fl.recommended_fleet AS "Target Fleet",
            fl.priority_score AS "Priority (1-10)",
            '$' || TO_CHAR(fl.annual_loss_saved_usd, 'FM999,999,999') AS "Wheel Loss Eliminated",
            fl.operational_strategy AS "Impact of Vula's AgTech Services"
        FROM fact_pipeline_leads fl
        JOIN dim_farms f ON fl.farm_id = f.farm_id
        JOIN dim_crop_systems cs ON fl.farm_id = cs.farm_id
        ORDER BY fl.priority_score DESC, fl.cultivated_ha DESC;
        """

    def get_excel_column_widths(self) -> dict:
        return {
            1: 32, 2: 18, 3: 16, 4: 26, 5: 22, 6: 28, 7: 34,
            8: 14, 9: 28, 10: 36, 11: 14, 12: 22, 13: 48
        }

TaskRegistry.register(FarmerClientTask())