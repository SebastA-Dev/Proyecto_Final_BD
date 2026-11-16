with open('DDLTablas.sql', 'r', encoding='utf-8') as f:
    sql = f.read()

import re

# Find tables for terceros, transporte, inventarios, compras
for schema in ['terceros', 'transporte', 'inventarios', 'compras']:
    print(f"==================== {schema.upper()} ====================")
    pattern = rf'CREATE TABLE\s+(?:IF NOT EXISTS\s+)?{schema}\.([\w_]+)\s*\((.*?)\);'
    matches = re.findall(pattern, sql, re.DOTALL | re.IGNORECASE)
    for table_name, table_body in matches:
        print(f"\n--- {schema}.{table_name} ---")
        for line in table_body.strip().split('\n'):
            line_s = line.strip()
            if line_s:
                print(" ", line_s)
