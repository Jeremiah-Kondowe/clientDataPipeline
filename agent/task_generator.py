import time
from typing import List
from core.base_task import BaseMiningTask
from agent.gemini_client import GenericGeminiClient
from database import DatabasePool

class TaskBulkGenerator:
    def __init__(self, task: BaseMiningTask):
        self.task = task
        self.client = GenericGeminiClient(
            system_instruction=task.get_system_instruction(),
            schema=task.pydantic_schema
        )

    def get_existing_names(self) -> List[str]:
        query = self.task.get_existing_names_query()
        with DatabasePool.get_cursor(commit=False) as cur:
            cur.execute(query)
            return [row[0] for row in cur.fetchall()]

    def generate(self, target_count: int) -> list:
        existing = self.get_existing_names()
        print(f"[{self.task.task_name.upper()}] Existing DB baseline: {len(existing)} records.")
        print(f"[{self.task.task_name.upper()}] Mining target: {target_count} unique qualified profiles.")

        collected = []
        batch_size = 35
        iteration = 1

        while len(collected) < target_count:
            needed = min(batch_size, target_count - len(collected))
            prompt = self.task.get_mining_prompt(needed, existing)
            
            raw_batch = self.client.generate_structured(prompt)
            added_in_batch = 0

            for item in raw_batch:
                name = getattr(item, "company_name", getattr(item, "farm_name", None))
                if name and name.strip().lower() not in [n.lower() for n in existing]:
                    evaluated = self.task.evaluate_and_filter(item)
                    if evaluated:
                        collected.append(evaluated)
                        existing.append(name.strip())
                        added_in_batch += 1

            print(f"[{self.task.task_name.upper()}] Batch #{iteration} added {added_in_batch} valid leads. (Progress: {len(collected)}/{target_count})")
            iteration += 1
            time.sleep(2)

            if iteration > 15:
                print(f"[{self.task.task_name.upper()}] Reached iteration ceiling.")
                break

        return collected[:target_count]