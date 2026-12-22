#!/usr/bin/env python3
"""Actual seed installation + namespace audit; each shard uses its own isolated library."""
import argparse, csv, json
from pathlib import Path
import manage, runtime

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--shard",type=int,default=0)
    p.add_argument("--shards",type=int,default=1)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--rscript")
    a=p.parse_args()
    if not 0<=a.shard<a.shards: p.error("Expected 0 <= shard < shards")
    names=sorted({r["package"] for r in manage.seed_rows()},key=str.lower)[a.shard::a.shards]
    out=a.output.resolve(); out.mkdir(parents=True,exist_ok=True)
    lib=out/"library"; lib.mkdir(exist_ok=True)
    result={"shard":a.shard,"shards":a.shards,"selected":len(names),"requested":names}
    installed={}; health={}; error=None
    try:
        info=runtime.choose(out,a.rscript)
        result["R"]=info
        installed={r["package"]:r["status"] for r in manage.backend(info["rscript"],"install",lib,names,out/"install.csv")}
        health={r["package"]:r["status"] for r in manage.backend(info["rscript"],"check",lib,names,out/"health.csv")}
    except Exception as exc:
        error=str(exc)
    rows=[]
    for name in names:
        i=installed.get(name,"not_tested"); h=health.get(name,"not_tested")
        status="passed" if i in {"installed","healthy","updated"} and h=="healthy" else "unavailable" if i=="unavailable" else "failed" if i not in {"not_tested"} else "not_tested"
        rows.append(dict(package=name,install=i,health=h,status=status))
    with (out/"audit.csv").open("w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=("package","install","health","status"));w.writeheader();w.writerows(rows)
    result["counts"]={s:sum(r["status"]==s for r in rows) for s in ("passed","unavailable","failed","not_tested")}
    result["dependency_failures"]={k:v for k,v in health.items() if k not in names and v!="healthy"}
    result["error"]=error
    result["all_passed"]=not error and not result["dependency_failures"] and result["counts"]["passed"]==len(names)
    (out/"audit.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(json.dumps(result,indent=2))
    return 0 if result["all_passed"] else 1
if __name__=="__main__": raise SystemExit(main())
