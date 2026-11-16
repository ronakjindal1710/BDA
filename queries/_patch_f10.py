from pathlib import Path

old = "SELECT date_trunc('week', ts) AS week_start"
new = "SELECT CAST(date_trunc('week', ts) AS DATE) AS week_start"
for name in ("queries/sql/F10.sql", "queries/sql/F10_mod.sql", "queries/generate_sql_eft.py"):
    p = Path(name)
    s = p.read_text(encoding="utf-8")
    if old in s:
        p.write_text(s.replace(old, new), encoding="utf-8")
        print("patched", name)
    else:
        print("no match", name)
