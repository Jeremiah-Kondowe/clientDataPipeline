import re
import csv
from pathlib import Path
from openpyxl import Workbook
from openpyxl.worksheet.table import Table, TableStyleInfo
from openpyxl.styles import Font, Alignment
from openpyxl.utils import get_column_letter

class VersionedExporter:
    @staticmethod
    def get_next_version_title(output_dir: Path, title_prefix: str) -> str:
        output_dir.mkdir(parents=True, exist_ok=True)
        pattern = re.compile(rf"{re.escape(title_prefix)}\s+1\.(\d+)", re.IGNORECASE)

        highest_minor = -1
        for f in output_dir.iterdir():
            match = pattern.search(f.name)
            if match:
                minor = int(match.group(1))
                if minor > highest_minor:
                    highest_minor = minor

        next_minor = highest_minor + 1
        return f"{title_prefix} 1.{next_minor}"

    @classmethod
    def export_task_batch(cls, records: list, output_dir: Path, title_prefix: str, col_widths: dict) -> dict:
        if not records:
            print("[Exporter] No records to export.")
            return {}

        base_title = cls.get_next_version_title(output_dir, title_prefix)
        csv_path = output_dir / f"{base_title}.csv"
        xlsx_path = output_dir / f"{base_title}.xlsx"

        headers = list(records[0].keys())

        # 1. Export CSV
        with open(csv_path, mode="w", encoding="utf-8-sig", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(headers)
            for r in records:
                writer.writerow(list(r.values()))

        # 2. Export Styled Excel Table
        wb = Workbook()
        ws = wb.active
        ws.title = "Target_Profiles"
        ws.views.sheetView[0].showGridLines = True

        # Formatted readable headers
        clean_headers = [h.replace("_", " ").title() for h in headers]
        ws.append(clean_headers)
        for r in records:
            ws.append(list(r.values()))

        max_row = ws.max_row
        max_col = ws.max_column

        safe_table_name = re.sub(r"[^a-zA-Z0-9_]", "", base_title)
        table_ref = f"A1:{get_column_letter(max_col)}{max_row}"
        tab = Table(displayName=safe_table_name, ref=table_ref)
        tab.tableStyleInfo = TableStyleInfo(name="TableStyleMedium9", showRowStripes=True)
        ws.add_table(tab)

        ws.row_dimensions[1].height = 28
        data_font = Font(name="Calibri", size=10)
        wrap_align = Alignment(vertical="top", wrap_text=True)
        std_align = Alignment(vertical="top")

        for c in range(1, max_col + 1):
            letter = get_column_letter(c)
            ws.column_dimensions[letter].width = col_widths.get(c, 24)
            for row_idx in range(2, max_row + 1):
                cell = ws.cell(row=row_idx, column=c)
                cell.font = data_font
                # Enable wrap for description columns
                cell.alignment = wrap_align if c in [4, 5, 10, 11] else std_align

        wb.save(xlsx_path)
        print("=" * 70)
        print(f"SUCCESS: Exported {len(records)} records")
        print(f"  -> CSV:  {csv_path.resolve()}")
        print(f"  -> XLSX: {xlsx_path.resolve()}")
        print("=" * 70)

        return {"csv": csv_path, "xlsx": xlsx_path, "title": base_title}