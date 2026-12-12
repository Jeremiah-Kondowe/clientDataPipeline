from typing import Dict
from core.base_task import BaseMiningTask

class TaskRegistry:
    _registry: Dict[str, BaseMiningTask] = {}

    @classmethod
    def register(cls, task: BaseMiningTask):
        cls._registry[task.task_name] = task

    @classmethod
    def get(cls, task_name: str) -> BaseMiningTask:
        if task_name not in cls._registry:
            valid = list(cls._registry.keys())
            raise ValueError(f"Task '{task_name}' not found. Available tasks: {valid}")
        return cls._registry[task_name]

    @classmethod
    def list_tasks(cls) -> list:
        return list(cls._registry.keys())