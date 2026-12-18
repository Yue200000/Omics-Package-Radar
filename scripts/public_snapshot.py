"""Publish public package metadata only; never export private local state."""
import csv,json,shutil,sys
from pathlib import Path
src,dst=map(Path,sys.argv[1:3])
report=json.loads((src/"catalog-refresh.json").read_text(encoding="utf-8"))
for name in ("cran","bioc_software","bioc_annotation","bioc_experiment","omics_taskview"):
 if not report.get("source_counts",{}).get(name):raise SystemExit("Required official source failed: "+name)
dst.mkdir(parents=True,exist_ok=True)
for name in ("catalog.csv","registry.csv"):shutil.copy2(src/name,dst/name)
leads=json.loads((src/"research-leads.json").read_text(encoding="utf-8"))
# Do not republish article abstracts or other copied prose in the public directory.
for lead in leads:
 for field in ("abstract","description"):lead.pop(field,None)
(dst/"research-leads.json").write_text(json.dumps(leads,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
report.pop("changes",None)
(dst/"catalog-refresh.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print(json.dumps(report,ensure_ascii=False,indent=2))
