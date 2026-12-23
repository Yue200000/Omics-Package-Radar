#!/usr/bin/env python3
"""Actual seed installation + namespace audit; each shard uses its own isolated library."""
import argparse, csv, json
from collections import Counter
from pathlib import Path
import manage, runtime

def seed_names():
    # R package names are case-sensitive; the second key makes every shard's
    # order identical even across separately randomized Python processes.
    return sorted({r["package"] for r in manage.seed_rows()},key=lambda p:(p.lower(),p))

def shard_names(shard, shards):
    return seed_names()[shard::shards]

def verify_all(root, shards):
    """Check membership across all shard artifacts, even when installs failed."""
    expected=set(seed_names()); seen=[]; counts=Counter(); errors=[]
    for shard in range(shards):
        folder=root/f"seed-audit-{shard}"/"seed-audit"
        try:
            with (folder/"audit.csv").open(encoding="utf-8-sig",newline="") as f:
                rows=list(csv.DictReader(f))
            report=json.loads((folder/"audit.json").read_text(encoding="utf-8"))
            names=[r["package"] for r in rows]
            seen.extend(names)
            shard_counts=Counter(r["status"] for r in rows)
            counts.update(shard_counts)
            if names!=shard_names(shard,shards) or report["requested"]!=names or report["shard"]!=shard or report["shards"]!=shards:
                errors.append(f"Shard {shard}: incorrect membership or report identity")
            if any(r["status"] not in {"passed","failed","unavailable","not_tested"} or (r["status"]=="passed" and (r["install"] not in {"installed","healthy","updated"} or r["health"]!="healthy")) for r in rows):
                errors.append(f"Shard {shard}: inconsistent candidate status")
            if dict(shard_counts)!= {k:v for k,v in report["counts"].items() if v}:
                errors.append(f"Shard {shard}: inconsistent status counts")
            if not report["all_passed"] or report["dependency_failures"] or report["error"]:
                errors.append(f"Shard {shard}: incomplete or failed installation/namespace audit")
        except Exception as exc:
            errors.append(f"Shard {shard}: {exc}")
    duplicates=sorted(k for k,v in Counter(seen).items() if v>1)
    missing=sorted(expected-set(seen)); extra=sorted(set(seen)-expected)
    result={"expected":len(expected),"audited_rows":len(seen),"unique_audited":len(set(seen)),"counts":dict(counts),"missing":missing,"duplicate":duplicates,"extra":extra,"errors":errors}
    result["all_passed"]=not (errors or duplicates or missing or extra) and counts["passed"]==len(expected)
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--shard",type=int,default=0)
    p.add_argument("--shards",type=int,default=1)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--rscript")
    p.add_argument("--aggregate",type=Path,help="Directory containing all downloaded shard artifacts")
    a=p.parse_args()
    if a.shards<1:p.error("Expected at least one shard")
    if a.aggregate is not None:
        result=verify_all(a.aggregate,a.shards)
        a.output.mkdir(parents=True,exist_ok=True)
        (a.output/"aggregate.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
        print(json.dumps(result,indent=2))
        return 0 if result["all_passed"] else 1
    if not 0<=a.shard<a.shards: p.error("Expected 0 <= shard < shards")
    names=shard_names(a.shard,a.shards)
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
