import os
import csv
from openpyxl import Workbook
from openpyxl.worksheet.table import Table, TableStyleInfo
from openpyxl.styles import Font, Alignment
from openpyxl.utils import get_column_letter

# 1. Locate the file (handles with or without .csv extension)
base_name = "Vula_AgroTargetClients"
input_file = None

if os.path.exists(base_name):
    input_file = base_name
elif os.path.exists(base_name + ".csv"):
    input_file = base_name + ".csv"
else:
    print(f"Error: Could not find '{base_name}' or '{base_name}.csv'")
    print(f"Files found in current directory: {os.listdir('.')}")
    exit(1)

output_file = "Vula_AgroTargetClients.xlsx"

# 2. Read with encoding auto-fallback (handles PowerShell UTF-16 and standard UTF-8)
rows = []
for encoding in ["utf-8-sig", "utf-16", "utf-8", "cp1252"]:
    try:
        with open(input_file, mode="r", encoding=encoding) as f:
            reader = csv.reader(f)
            data = [row for row in reader if any(field.strip() for field in row)]
            if len(data) > 1:
                rows = data
                print(f"Successfully read '{input_file}' using {encoding} encoding.")
                break
    except Exception:
        continue

if len(rows) <= 1:
    print(f"Error: '{input_file}' appears to be empty or unreadable.")
    exit(1)

# 3. Build Excel Workbook
wb = Workbook()
ws = wb.active
ws.title = "Target_Clients"
ws.views.sheetView[0].showGridLines = True

for row in rows:
    ws.append(row)

max_row = ws.max_row
max_col = ws.max_column

# 4. Add Native Excel Table (with auto-filters & green theme)
table_range = f"A1:{get_column_letter(max_col)}{max_row}"
tab = Table(displayName="TargetClientsTable", ref=table_range)
tab.tableStyleInfo = TableStyleInfo(
    name="TableStyleMedium9",
    showFirstColumn=False,
    showLastColumn=False,
    showRowStripes=True,
    showColumnStripes=False
)
ws.add_table(tab)

# 5. Column Widths & Multi-Line Word Wrap
col_widths = {
    1: 34,  # Farm_Name
    2: 24,  # Location
    3: 28,  # Person of Contact
    4: 30,  # Contact
    5: 18,  # Area(ha)
    6: 30,  # Specified crop
    7: 50,  # Impact of Vula's AgTech Services
    8: 40   # Comment // Outreach Status
}

ws.row_dimensions[1].height = 26

for col in range(1, max_col + 1):
    col_letter = get_column_letter(col)
    ws.column_dimensions[col_letter].width = col_widths.get(col, 22)

    for row in range(2, max_row + 1):
        cell = ws.cell(row=row, column=col)
        cell.font = Font(name="Calibri", size=10)

        # Wrap long text on descriptions
        if col in [6, 7, 8]:
            cell.alignment = Alignment(vertical="top", wrap_text=True)
        else:
            cell.alignment = Alignment(vertical="top")

# 6. Save File
wb.save(output_file)
print("=" * 60)
print(f"SUCCESS: Generated '{output_file}'")
print(f"Total Rows: {max_row - 1} | Total Columns: {max_col}")
print("=" * 60)