import argparse
from pathlib import Path
from config import Config
from database import DatabasePool
from core.registry import TaskRegistry
from agent.task_generator import TaskBulkGenerator
from exporter.versioned_exporter import VersionedExporter

# Import tasks to auto-register them
import tasks.sub_dealers

def run_task_generation(task_name: str, count: int):
    task = TaskRegistry.get(task_name)
    
    print("\n" + "=" * 70)
    print(f"  VULA AGRO INTELLIGENCE PIPELINE: TASK [{task.task_name.upper()}]")
    print(f"  Target: {count} Qualified Profiles | Model: {Config.GEMINI_MODEL}")
    print("=" * 70)

    # 1. Run Bulk Mining & Evaluation
    generator = TaskBulkGenerator(task)
    qualified_records = generator.generate(target_count=count)
    print(f"\n[Pipeline] Successfully qualified {len(qualified_records)} partners.")

    # 2. Persist to PostgreSQL
    print(f"[Pipeline] Upserting records into PostgreSQL database ('{Config.PG_DATABASE}')...")
    with DatabasePool.get_cursor(commit=True) as cur:
        for rec in qualified_records:
            task.upsert_to_database(cur, rec)
    print("[Pipeline] PostgreSQL tables updated successfully.")

    # 3. Export Versioned Files (e.g. VulaAgroSubDealers 1.0.xlsx)
    target_output_dir = Config.BASE_DIR / "reports" / task.output_subfolder
    col_widths = task.get_excel_column_widths()
    VersionedExporter.export_task_batch(
        records=qualified_records,
        output_dir=target_output_dir,
        title_prefix=task.excel_title_prefix,
        col_widths=col_widths
    )

def main():
    parser = argparse.ArgumentParser(description="Vula Agro Modular AgTech Data Mining Pipeline")
    parser.add_argument("-t", "--task", type=str, default="sub_dealers",
                        choices=TaskRegistry.list_tasks(),
                        help=f"Target mining task (available: {TaskRegistry.list_tasks()})")
    parser.add_argument("-g", "--generate", type=int, default=50,
                        help="Number of qualified records to generate on demand (default: 50)")

    args = parser.parse_args()

    try:
        DatabasePool.initialize()
        run_task_generation(args.task, args.generate)
    finally:
        DatabasePool.close_all()

if __name__ == "__main__":
    main()