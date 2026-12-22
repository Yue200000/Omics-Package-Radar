"""Generate browsable per-category package manifests from the single authoritative seed."""
import argparse,csv,io
from pathlib import Path
import manage
def manifests():
 rows=manage.seed_rows()
 keys=manage.category_counts()
 out={}
 for key in keys:
  f=io.StringIO(newline="")
  w=csv.DictWriter(f,fieldnames=("package","categories","tier","origin","evidence"),lineterminator="\n")
  w.writeheader();w.writerows(r for r in rows if key in r["categories"].split(";"))
  out[key+".csv"]=f.getvalue()
 return out
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument("--check",action="store_true");a=p.parse_args()
 target=Path(__file__).resolve().parent.parent/"references/categories"
 data=manifests()
 if a.check:
  errors=[n for n,s in data.items() if not (target/n).is_file() or (target/n).read_text(encoding="utf-8")!=s]
  if errors:raise SystemExit("Regenerate category manifests: "+", ".join(errors))
  print(f"{len(data)} category manifests match the seed.");return
 target.mkdir(parents=True,exist_ok=True)
 for name,content in data.items():(target/name).write_text(content,encoding="utf-8")
 print(f"Generated {len(data)} category manifests.")
if __name__=="__main__":main()
