import os
import re
import csv
import json
import argparse
from pathlib import Path
from datetime import datetime
from config import Config
from database import DatabasePool
from core.registry import TaskRegistry
from agent.task_generator import TaskBulkGenerator

# Import tasks to auto-register them
import tasks.sub_dealers
import tasks.farmers

CACHE_DIR = Config.BASE_DIR / "data" / "cache"
STAGING_DIR = Config.BASE_DIR / "data" / "staged"
REPORTS_DIR = Config.BASE_DIR / "reports"

# ==============================================================================
# 1. WRITE-AHEAD STAGING LAYER (JSON + CSV ARTIFACTS)
# ==============================================================================
def get_next_version_title(output_dir: Path, prefix: str) -> str:
    """Scans for existing versions and auto-increments: 1.0 -> 1.1 -> 1.2..."""
    output_dir.mkdir(parents=True, exist_ok=True)
    pattern = re.compile(rf"{re.escape(prefix)}\s+1\.(\d+)", re.IGNORECASE)
    
    highest_minor = -1
    for f in output_dir.iterdir():
        match = pattern.search(f.name)
        if match:
            minor = int(match.group(1))
            if minor > highest_minor:
                highest_minor = minor

    return f"{prefix} 1.{highest_minor + 1}"

def stage_artifacts(task_name: str, records: list, prefix: str) -> dict:
    """
    CRITICAL FAILOVER:
    Immediately writes both JSON and CSV to disk BEFORE database transactions.
    """
    if not records:
        print("[Staging Error] No records to stage.")
        return {}

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    STAGING_DIR.mkdir(parents=True, exist_ok=True)
    task_reports_dir = REPORTS_DIR / task_name
    task_reports_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    version_title = get_next_version_title(task_reports_dir, prefix)

    # 1. Write JSON Backup (Permanent cache + Last batch pointer)
    json_latest_path = CACHE_DIR / f"{task_name}_latest.json"
    json_archive_path = CACHE_DIR / f"{task_name}_{timestamp}.json"
    
    with open(json_latest_path, "w", encoding="utf-8") as f:
        json.dump(records, f, indent=2, ensure_ascii=False)
    with open(json_archive_path, "w", encoding="utf-8") as f:
        json.dump(records, f, indent=2, ensure_ascii=False)

    # 2. Write CSV Artifacts (Standard RFC 4180 format with UTF-8-SIG for downstream tools)
    csv_versioned_path = task_reports_dir / f"{version_title}.csv"
    csv_latest_path = STAGING_DIR / f"{task_name}_latest.csv"

    headers = list(records[0].keys())

    def write_csv(filepath: Path):
        with open(filepath, mode="w", encoding="utf-8-sig", newline="") as f:
            writer = csv.writer(f)
            # Write clean header row
            writer.writerow([h.replace("_", " ").title() for h in headers])
            for r in records:
                row_values = []
                for h in headers:
                    val = r.get(h, "")
                    if isinstance(val, list):
                        val = ", ".join(str(x) for x in val)
                    row_values.append(val)
                writer.writerow(row_values)

    write_csv(csv_versioned_path)
    write_csv(csv_latest_path)

    print("\n" + "=" * 70)
    print("  WRITE-AHEAD STAGING COMPLETE (ARTIFACTS SECURED ON DISK)")
    print("=" * 70)
    print(f"  [JSON Cache]  -> {json_latest_path.resolve()}")
    print(f"  [CSV Version] -> {csv_versioned_path.resolve()}")
    print(f"  [CSV Latest]  -> {csv_latest_path.resolve()}")
    print("=" * 70 + "\n")

    return {
        "version_title": version_title,
        "csv_path": csv_versioned_path,
        "json_path": json_latest_path
    }

def load_cached_leads(task_name: str) -> list:
    """Loads the last mined batch from local disk cache."""
    cache_file = CACHE_DIR / f"{task_name}_latest.json"
    if cache_file.exists():
        with open(cache_file, "r", encoding="utf-8") as f:
            return json.load(f)
    return []

# ==============================================================================
# 2. MAIN ORCHESTRATION PIPELINE
# ==============================================================================
def run_task_generation(task_name: str, count: int, retry_cache: bool = False):
    task = TaskRegistry.get(task_name)
    
    print("\n" + "=" * 70)
    print(f"  VULA AGRO INTELLIGENCE PIPELINE: TASK [{task.task_name.upper()}]")
    print(f"  Target: {count} Qualified Profiles | Model: {Config.GEMINI_MODEL}")
    print("=" * 70)

    # Step 1: Acquire Qualified Leads
    if retry_cache:
        qualified_records = load_cached_leads(task_name)
        if not qualified_records:
            print("[Cache Error] No cached JSON found. Mining live from Gemini...")
            generator = TaskBulkGenerator(task)
            qualified_records = generator.generate(target_count=count)
        else:
            print(f"[Cache Hit] Re-using {len(qualified_records)} records from local disk cache.")
    else:
        generator = TaskBulkGenerator(task)
        qualified_records = generator.generate(target_count=count)

    if not qualified_records:
        print("[Pipeline] No records qualified. Terminating.")
        return

    # Step 2: IMMEDIATE WRITE-AHEAD STAGING (JSON + CSV)
    # This guarantees your files exist on disk BEFORE touching PostgreSQL
    artifacts = stage_artifacts(
        task_name=task_name,
        records=qualified_records,
        prefix=task.excel_title_prefix
    )

    # Step 3: Database Persistence (Isolated in Try/Except Block)
    print(f"[Pipeline] Sinking records into PostgreSQL database ('{Config.PG_DATABASE}')...")
    try:
        with DatabasePool.get_cursor(commit=True) as cur:
            for rec in qualified_records:
                task.upsert_to_database(cur, rec)
        print("[Pipeline] PostgreSQL database synced successfully.")
    except Exception as db_err:
        print("\n" + "!" * 70)
        print(f"[DATABASE WARNING] PostgreSQL persistence failed: {db_err}")
        print("  -> BUT YOUR DATA IS NOT LOST.")
        print(f"  -> Your clean CSV is ready to use: '{artifacts['csv_path'].name}'")
        print(f"  -> To push to DB later after fixing tables: python pipeline.py --task {task_name} --retry-cache")
        print("!" * 70 + "\n")

    print(f"\nPipeline finished. Ready to feed '{artifacts['csv_path'].name}' to your generators.")

def main():
    parser = argparse.ArgumentParser(description="Vula Agro Modular AgTech Data Mining Pipeline")
    parser.add_argument("-t", "--task", type=str, default="farmers",
                        choices=TaskRegistry.list_tasks(),
                        help=f"Target mining task (available: {TaskRegistry.list_tasks()})")
    parser.add_argument("-g", "--generate", type=int, default=50,
                        help="Number of qualified records to generate on demand (default: 50)")
    parser.add_argument("--retry-cache", action="store_true",
                        help="Re-sync the last mined batch from local disk without calling Gemini API")

    args = parser.parse_args()

    try:
        DatabasePool.initialize()
        run_task_generation(args.task, args.generate, retry_cache=args.retry_cache)
    finally:
        DatabasePool.close_all()

if __name__ == "__main__":
    main()