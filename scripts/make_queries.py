import pandas as pd
from pathlib import Path

out = Path("data/test/queries.csv")
if out.exists():
    raise SystemExit("data/test/queries.csv already exists - not overwriting it.")
files = sorted(p for p in Path("data/test").rglob("*") if p.suffix.lower() in {".jpg", ".jpeg", ".jfif", ".png", ".webp"})
pd.DataFrame({"query_path": [p.as_posix() for p in files], "article_type": "", "correct_id": ""}).to_csv(out, index=False)
print(len(files), "photos listed in", out)