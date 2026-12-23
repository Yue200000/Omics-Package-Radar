"""Fresh hosted-user installation from a source ZIP. Never run on an established user profile."""
import argparse, csv, hashlib, json, os, platform, shutil, subprocess, sys, tempfile, urllib.request, zipfile
from pathlib import Path
import manage, runtime, scheduler

PROFILE = "proteomics,single_cell,spatial_omics,bulk_transcriptomics"

def verify_archive_identity(src, checkout, sha):
    # Compare committed blob bytes, not a checkout that Git may convert to CRLF.
    for name in ("VERSION", "SKILL.md"):
        expected=subprocess.check_output(["git","cat-file","blob",f"{sha}:{name}"],cwd=checkout)
        actual=src/name
        if not actual.is_file() or actual.read_bytes()!=expected:
            raise RuntimeError(f"Downloaded archive does not match commit {sha}: {name}")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--selection",choices=["starter","four-domains"],required=True)
    p.add_argument("--weekly",action="store_true")
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    if os.getenv("GITHUB_ACTIONS")!="true":
        p.error("This test modifies the fresh CI runner's actual R user profile and scheduler; run only on a disposable GitHub runner.")
    out=a.output.resolve();out.mkdir(parents=True,exist_ok=True)
    state=Path.home()/".omics-package-radar"
    if state.exists():
        p.error("Expected a fresh user with no existing Radar state")
    env=dict(os.environ);env.pop("R_PROFILE_USER",None);env.pop("RENV_PROJECT",None)
    result={"platform":platform.system(),"selection":a.selection,"weekly_requested":a.weekly,"steps":[],"error":None}
    def run(label,cmd,cwd,check=True):
        print(f"\n--- {label} ---",flush=True)
        proc=subprocess.run([str(x) for x in cmd],cwd=cwd,env=env,stdin=subprocess.DEVNULL,check=False)
        result["steps"].append({"name":label,"exit":proc.returncode})
        if check and proc.returncode:raise RuntimeError(f"{label} exited {proc.returncode}")
        return proc.returncode
    try:
        with tempfile.TemporaryDirectory(prefix="radar new user ") as temp:
            root=Path(temp);archive=root/"download.zip";src=root/"Omics Package Radar"
            # Exercise the actual anonymous public GitHub download, pinned to this exact commit.
            sha=subprocess.check_output(["git","rev-parse","HEAD"],cwd=manage.ROOT,text=True).strip()
            repo=os.environ["GITHUB_REPOSITORY"]
            if sha!=os.environ["GITHUB_SHA"]:
                raise RuntimeError("Checkout does not match the workflow commit")
            url=f"https://github.com/{repo}/archive/{sha}.zip"
            with urllib.request.urlopen(url,timeout=180) as response, archive.open("wb") as target:
                shutil.copyfileobj(response,target)
            result["archive"]={"commit":sha,"url":url,"sha256":hashlib.sha256(archive.read_bytes()).hexdigest(),"size":archive.stat().st_size}
            unpacked=root/"unpacked"
            with zipfile.ZipFile(archive) as z:
                z.extractall(unpacked)
            entries=list(unpacked.iterdir())
            if len(entries)!=1 or not entries[0].is_dir():
                raise RuntimeError("Unexpected GitHub archive layout")
            entries[0].rename(src)
            verify_archive_identity(src,manage.ROOT,sha)
            result["steps"].append({"name":"Download public commit ZIP and extract into path with spaces","exit":0})
            selected=["--profile","starter","--package","limma"] if a.selection=="starter" else ["--categories",PROFILE]
            launcher=["cmd.exe","/d","/c","install.cmd"] if os.name=="nt" else ["sh","install.sh"]
            base=[sys.executable,str(src/"scripts/manage.py"),"--global"]
            # Full actual installation: no skipped catalog, no skipped packages, no skipped schedule.
            rc=run("Run downloaded installer with real R, catalog and weekly scheduling",launcher+["--global","--no-rstudio",*selected,"--agent","codex","--auto-update"],src,check=False)
            result["requested"]=len(manage.select(state,"starter" if a.selection=="starter" else PROFILE,["limma"] if a.selection=="starter" else []))
            result["skill_installed"]=(Path.home()/".agents/skills/omics-package-radar/SKILL.md").is_file()
            # Capture failed/unavailable candidates even when the installer correctly refuses promotion.
            install_reports=sorted((state/"reports").glob("*-install.csv"))
            if install_reports:
                with install_reports[-1].open(encoding="utf-8-sig",newline="") as f: rows=list(csv.DictReader(f))
                result["requested_statuses"]={r["package"]:r["status"] for r in rows}
                result["requested_details"]={r["package"]:r.get("detail","") for r in rows if r.get("detail")}
            if rc:raise RuntimeError(f"Installer exited {rc}; inspect console and package reports")
            assert result["skill_installed"],"Agent skill missing"
            assert (state/"catalog-refresh.json").is_file(),"Catalog refresh report missing"
            catalog=json.loads((state/"catalog-refresh.json").read_text(encoding="utf-8"))
            result["catalog_source_counts"]=catalog.get("source_counts",{})
            assert all(result["catalog_source_counts"].get(k,0)>0 for k in ("cran","bioc_software","omics_taskview")), "Initial catalog sources incomplete"
            run("Verify every explicitly selected package and dependency",base+["check",*selected],src)
            install_reports=sorted((state/"reports").glob("*-install.csv"))
            assert install_reports,"No installation report"
            with install_reports[-1].open(encoding="utf-8-sig",newline="") as f: rows=list(csv.DictReader(f))
            result["requested_statuses"]={r["package"]:r["status"] for r in rows}
            assert all(s in {"installed","healthy","updated"} for s in result["requested_statuses"].values()),"Some requested packages were unavailable or failed"
            startup=json.loads((state/"r-startup.json").read_text(encoding="utf-8"))
            result["startup"]=startup
            assert startup.get("registered"),"Global R startup was not registered"
            info=runtime.choose(state)
            # Launch normal R (not --vanilla) to verify activation, not only generated files.
            env["RADAR_EXPECTED_LIBRARY"]=str(manage.active(state))
            run("Restart R and load installed package from registered library",[info["rscript"],"--no-site-file","--no-restore","-e",'stopifnot(normalizePath(.libPaths()[1],winslash="/")==normalizePath(Sys.getenv("RADAR_EXPECTED_LIBRARY"),winslash="/")); stopifnot(requireNamespace("limma",quietly=TRUE) || requireNamespace("OlinkAnalyze",quietly=TRUE)); print(.libPaths())'],src)
            sched=scheduler.status(state);result["scheduler"]=sched
            assert sched.get("registered") and sched.get("apply_package_updates") and sched.get("day")=="Monday" and sched.get("hour")==8,"Weekly job not registered as selected"
            run("Verify real native timed trigger",base+["schedule-test","--timeout","150"],src)
            if a.weekly:
                run("Run actual scheduled maintenance command once",sched["command"],src)
                weekly=json.loads((state/"weekly-last-run.json").read_text(encoding="utf-8"))
                result["weekly"]=weekly
                assert weekly.get("catalog_status")=="ok" and weekly.get("package_status")=="updated","Weekly update did not complete successfully"
            run("Final doctor with real library and scheduler",base+["doctor","--require-library","--require-schedule"],src)
    except Exception as exc:
        result["error"]=str(exc)
    finally:
        if state.exists():
            for n in ("reports","scheduler-selftest"):
                if (state/n).is_dir():shutil.copytree(state/n,out/n,dirs_exist_ok=True)
            for n in ("doctor.json","catalog-refresh.json","scheduler.json","scheduler-test.json","r-startup.json","r-selected.json","installation.json","weekly-last-run.json"):
                if (state/n).is_file():shutil.copy2(state/n,out/n)
            if (state/"scheduler.json").is_file():
                try:scheduler.unschedule(state)
                except Exception as exc:result["cleanup_error"]=str(exc)
        result["passed"]=not result["error"] and not result.get("cleanup_error")
        (out/"onboarding.json").write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding="utf-8")
        print(json.dumps(result,indent=2,ensure_ascii=False))
    return 0 if result["passed"] else 1

if __name__=="__main__":raise SystemExit(main())
