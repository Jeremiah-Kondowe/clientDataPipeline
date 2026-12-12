from abc import ABC, abstractmethod
from typing import Type, List, Optional
from pathlib import Path
from pydantic import BaseModel

class BaseMiningTask(ABC):
    @property
    @abstractmethod
    def task_name(self) -> str:
        """Unique task identifier (e.g. 'sub_dealers', 'farmers')."""
        pass

    @property
    @abstractmethod
    def pydantic_schema(self) -> Type[BaseModel]:
        """Pydantic model representing a list of extracted entities."""
        pass

    @property
    @abstractmethod
    def output_subfolder(self) -> str:
        """Target folder name under reports/ (e.g. 'sub_dealers')."""
        pass

    @property
    @abstractmethod
    def excel_title_prefix(self) -> str:
        """Prefix for ascending files (e.g. 'VulaAgroSubDealers')."""
        pass

    @abstractmethod
    def get_system_instruction(self) -> str:
        """System instructions for Gemini 3.8 Flash for this domain."""
        pass

    @abstractmethod
    def get_mining_prompt(self, count_needed: int, existing_names: List[str]) -> str:
        """Prompt to mine new, non-duplicated entities."""
        pass

    @abstractmethod
    def evaluate_and_filter(self, raw_item: BaseModel) -> Optional[dict]:
        """Deterministic business rules (filters out non-fits and scores leads)."""
        pass

    @abstractmethod
    def get_existing_names_query(self) -> str:
        """SQL query to fetch existing names to prevent duplicate mining."""
        pass

    @abstractmethod
    def upsert_to_database(self, cursor, qualified_record: dict):
        """Task-specific PostgreSQL upsert statement."""
        pass

    @abstractmethod
    def get_export_query(self) -> str:
        """SQL query to export live data into Excel."""
        pass

    @abstractmethod
    def get_excel_column_widths(self) -> dict:
        """Column width mapping for the generated openpyxl table."""
        pass 