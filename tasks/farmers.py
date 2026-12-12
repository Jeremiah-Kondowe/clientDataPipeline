import os
import re
from typing import List, Optional, Type
from pydantic import BaseModel, Field
from config import Config
from core.base_task import BaseMiningTask
from core.registry import TaskRegistry

# ==============================================================================
# 1. PYDANTIC SCHEMAS (CLEAN SCHEMA COMPATIBLE WITH GEMINI 3.8 FLASH)
# ==============================================================================
class RawFarmerLead(BaseModel):
    farm_name: str = Field(description="Commercial farm name or registered legal entity")
    cadastral_ref: Optional[str] = Field(default=None, description="Surveyed farm number (e.g. Farm No. 1672)")
    district: str = Field(description="Zambian district e.g. Mkushi, Chisamba, Mazabuka, Chibombo")
    province: str = Field(description="Zambian province e.g. Central, Southern, Copperbelt")
    hectares: float = Field(description="Cultivated agricultural area in hectares")
    crops: List[str] = Field(description="Primary crops grown (e.g. Wheat, Soya, Seed Maize, Sugarcane)")
    irrigation_system: Optional[str] = Field(default=None, description="Center Pivot, Furrow, Drip, or Rainfed")
    contact_person: Optional[str] = Field(default=None, description="Manager or Agronomist title")
    contact_details: Optional[str] = Field(default=None, description="Phone number (+260...) or email")

class FarmerLeadsPayload(BaseModel):
    leads: List[RawFarmerLead]

# ==============================================================================
# 2. FARMER MINING TASK SUBCLASS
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

        Strict Qualification Rules:
        1. Target only productive commercial farms cultivating 100 hectares or more.
        2. Must cultivate aerial-sprayable crops: Wheat, Soya, Commercial Maize, Hybrid Seed Maize, 
           Sugarcane, Tobacco, Malting Barley, Macadamia, or Export Potatoes.
        3. Target Zambian agricultural blocks: Mkushi, Chisamba, Chibombo, Mazabuka, Mpongwe, Serenje, Choma, Kabwe.
        4. Provide realistic Zambian contact phone numbers (+260...) and cadastral references.
        """

    def get_mining_prompt(self, count_needed: int, existing_names: List[str]) -> str:
        return f"""
        Mine and generate exactly {count_needed} unique commercial agricultural farm profiles in Zambia.

        Requirements:
        - Scale: 100 to 5,000 cultivated hectares.
        - Must include crop rotation details (e.g., winter wheat under pivot followed by summer soya/maize).
        - Must include realistic Zambian contacts (+260...).

        CRITICAL DEDUPLICATION RULE:
        Do NOT generate any of the following farms already stored in our PostgreSQL database:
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

        # Rule 5: Financial ROI Calculation (3.5% Wheel Trampling Avoidance)
        primary_key, meta = matched_meta[0]
        gross_per_ha = meta["yield_mt"] * meta["price_per_mt"]
        annual_loss_saved = round(item.hectares * gross_per_ha * meta["loss_pct"], 2)

        return {
            "farm_name": item.farm_name.strip(),
            "cadastral_ref": item.cadastral_ref.strip() if item.cadastral_ref else "N/A",
            "district": item.district.strip(),
            "province": item.province.strip(),
            "hectares": item.hectares,
            "crops": ", ".join(item.crops),
            "irrigation": item.irrigation_system or "Rainfed",
            "contact_person": item.contact_person or "Operations Management",
            "contact_details": item.contact_details or "N/A",
            "priority_score": score,
            "recommended_fleet": " + ".join(fleet),
            "annual_loss_saved_usd": annual_loss_saved,
            "operational_strategy": strategy
        }

    def get_existing_names_query(self) -> str:
        return "SELECT farm_name FROM dim_farms;"

    def upsert_to_database(self, cursor, record: dict):
        farm_query = """
        INSERT INTO dim_farms (farm_name, cadastral_ref, district, province, contact_person, contact_details, updated_at)
        VALUES (%s, %s, %s, %s, %s, %s, CURRENT_TIMESTAMP)
        ON CONFLICT (farm_name) DO UPDATE SET
            cadastral_ref = EXCLUDED.cadastral_ref,
            contact_person = EXCLUDED.contact_person,
            contact_details = EXCLUDED.contact_details,
            updated_at = CURRENT_TIMESTAMP
        RETURNING farm_id;
        """
        cursor.execute(farm_query, (
            record["farm_name"], record["cadastral_ref"], record["district"],
            record["province"], record["contact_person"], record["contact_details"]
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
            f.district || ', ' || f.province AS "Location",
            f.contact_person AS "Person of Contact",
            f.contact_details AS "Contact Details",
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
        return {1: 34, 2: 24, 3: 26, 4: 28, 5: 14, 6: 28, 7: 38, 8: 14, 9: 22, 10: 48}

# Auto-register this task with the Registry
TaskRegistry.register(FarmerClientTask())