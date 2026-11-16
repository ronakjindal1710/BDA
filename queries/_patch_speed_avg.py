"""One-off: make speed averages conditional on positive speeds; add pct_moderate to C05."""
from pathlib import Path

P = Path("queries/sql")
POS = "AVG(CASE WHEN speed > 0 THEN speed END)"

# (file, old, new)
EDITS = [
    ("C10.sql", "ROUND(AVG(speed), 2) AS avg_speed",
     "ROUND(AVG(CASE WHEN speed > 0 THEN speed END), 2) AS avg_speed"),
    ("D05.sql", "ROUND(AVG(c.speed), 2) AS avg_speed",
     "ROUND(AVG(CASE WHEN c.speed > 0 THEN c.speed END), 2) AS avg_speed"),
    ("D05_mod.sql", "ROUND(AVG(c.speed), 2) AS avg_speed",
     "ROUND(AVG(CASE WHEN c.speed > 0 THEN c.speed END), 2) AS avg_speed"),
    ("F02.sql", "ROUND(AVG(speed), 2) AS avg_speed",
     "ROUND(AVG(CASE WHEN speed > 0 THEN speed END), 2) AS avg_speed"),
    ("F02_mod.sql", "ROUND(AVG(speed), 2) AS avg_speed",
     "ROUND(AVG(CASE WHEN speed > 0 THEN speed END), 2) AS avg_speed"),
    ("F10.sql", "ROUND(AVG(speed), 2) AS avg_speed",
     "ROUND(AVG(CASE WHEN speed > 0 THEN speed END), 2) AS avg_speed"),
    ("F10_mod.sql", "ROUND(AVG(speed), 2) AS avg_speed",
     "ROUND(AVG(CASE WHEN speed > 0 THEN speed END), 2) AS avg_speed"),
    # C05: the temporal figure stacks moderate + heavy, so emit both shares.
    ("C05.sql",
     "  ROUND(100 * AVG(CASE WHEN level = 'heavy' THEN 1.0 ELSE 0.0 END), 2) AS pct_heavy\nFROM cong_eval",
     "  ROUND(100 * AVG(CASE WHEN level = 'moderate' THEN 1.0 ELSE 0.0 END), 2) AS pct_moderate,\n"
     "  ROUND(100 * AVG(CASE WHEN level = 'heavy' THEN 1.0 ELSE 0.0 END), 2) AS pct_heavy\nFROM cong_eval"),
    ("C05_mod.sql",
     "  ROUND(100 * AVG(CASE WHEN level = 'heavy' THEN 1.0 ELSE 0.0 END), 2) AS pct_heavy\nFROM cong_eval",
     "  ROUND(100 * AVG(CASE WHEN level = 'moderate' THEN 1.0 ELSE 0.0 END), 2) AS pct_moderate,\n"
     "  ROUND(100 * AVG(CASE WHEN level = 'heavy' THEN 1.0 ELSE 0.0 END), 2) AS pct_heavy\nFROM cong_eval"),
]

for name, old, new in EDITS:
    p = P / name
    s = p.read_text(encoding="utf-8")
    if old not in s:
        print("NO MATCH", name)
        continue
    p.write_text(s.replace(old, new, 1), encoding="utf-8")
    print("patched", name)
