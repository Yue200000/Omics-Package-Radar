"""Validate a previously interrupted first installation without reinstalling its packages."""
import argparse, csv, json, os, sys
from pathlib import Path
import manage, runtime, startup, discover

def recover(state, generation, register=False):
    state=state.resolve()
    if manage.active(state): raise RuntimeError("An active generation exists. Use check, install or update.")
    info=runtime.choose(state)
    root=state/"libraries"/("R-"+info["minor"])
    lib=(root/generation).resolve()
    if not generation or lib.parent!=root or not lib.is_dir() or lib.name!=generation:
        raise RuntimeError("Choose one existing generation for the selected R minor version.")
    spec=json.loads((state/"installation.json").read_text(encoding="utf-8"))
    report_dir=state/"reports"
    original=report_dir/(generation+"-install.requested.txt")
    wanted=original.read_text(encoding="utf-8").split()
    if spec["scope"]!="global" or not wanted or len(wanted)!=spec["selected_seed_packages"]:
        raise RuntimeError("Expected the original global installation selection.")
    manage.select(state,"none",wanted)
    if list(lib.glob("00LOCK*")):raise RuntimeError("R installation lock detected. Finish installation first.")
    lock=state/"operation.lock"
    with lock.open("x") as f:f.write(str(os.getpid()))
    try:
        report=report_dir/(manage.stamp()+"-recovery.csv")
        health=report.with_name(report.stem+"-health.csv")
        rows=manage.backend(info["rscript"],"check",lib,wanted,health)
        data={x["package"]:x for x in rows}
        if not set(wanted)<=data.keys():raise RuntimeError("Incomplete package report.")
        with report.open("x",encoding="utf-8",newline="") as out:
            w=csv.DictWriter(out,fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(data[n] for n in wanted)
        bad=[n for n,x in data.items() if x["status"]!="healthy"]
        print("Selected:",len(wanted),"including dependencies:",len(data),"failed:",bad,flush=True)
        if bad:raise RuntimeError("Repair failed packages first. See "+str(health))
        manage.promote(state,lib,info,report,None)
        if register:
            reg=startup.register(state,info)
            if reg["registered"]:reg["verified"]=startup.verify_startup(state,info)
            discover.atomic_text(state/"r-startup.json",json.dumps(reg,indent=2))
            print(reg)
        print("Active:",lib)
    finally:lock.unlink(missing_ok=True)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--state",type=Path,default=manage.DEFAULT)
    p.add_argument("--generation",required=True)
    p.add_argument("--register-startup",action="store_true")
    a=p.parse_args()
    recover(a.state,a.generation,a.register_startup)
