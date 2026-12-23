#!/usr/bin/env python3
"""Omics Package Radar: cross-platform R runtime and isolated package environment management."""
import argparse,csv,datetime as dt,json,os,platform,shutil,subprocess,sys
from pathlib import Path
import discover,runtime,scheduler,scheduler_test,install_scope
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
DEFAULT=Path.home()/".omics-package-radar"
STARTER={"BiocManager","renv","data.table","readxl","jsonlite","ggplot2","sandwich","survival","pROC"}
BAD={"failed","load_failed","install_failed","update_failed"}
def stamp():return dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
def run(cmd,**kw):return subprocess.run([str(x) for x in cmd],check=False,**kw)
def active(state):
 p=state/"current-library.txt"
 if p.exists():
  v=Path(p.read_text(encoding="utf-8").strip()).resolve()
  if v.is_dir() and state.resolve() in v.parents:return v
 return None
def seed_rows():return discover.csv_read(ROOT/"references/catalog-seed.csv")
CATEGORY_ALIASES={"single-cell":"single_cell","singlecell":"single_cell","variant":"genomics_variants","variants":"genomics_variants","variant-calling":"genomics_variants","genomics":"genomics_variants","spatial":"spatial_omics","spatial-transcriptomics":"spatial_omics","transcriptomics":"bulk_transcriptomics","metabolomics":"metabolomics_lipidomics","biomarker":"biomarker_ml","statistics":"clinical_statistics"}
def category_counts():
 rows=seed_rows()
 cats=sorted({c for r in rows for c in r["categories"].split(";")})
 return {c:sum(c in r["categories"].split(";") for r in rows) for c in cats}
def normalize_profile(profile):
 key=profile.strip().lower()
 if key in {"starter","core","all","none"}:return key
 cats=[CATEGORY_ALIASES.get(c.strip(),c.strip().replace("-","_")) for c in key.split(",")]
 known=category_counts()
 if set(cats)-set(known):raise RuntimeError("Unknown category/profile: "+", ".join(sorted(set(cats)-set(known)))+". Use list --categories or bootstrap --list-categories.")
 return ",".join(dict.fromkeys(cats))
def select(state,profile,packages=()):
 profile=normalize_profile(profile)
 rows=seed_rows()
 if profile=="starter":names=set(STARTER)
 elif profile=="core":names={r["package"] for r in rows if r["tier"]=="core"}
 elif profile=="all":names={r["package"] for r in rows}|{r["package"] for r in discover.csv_read(state/"catalog.csv") if r.get("tier")=="taskview" and r.get("origin")=="cran" and r.get("status")=="official_index"}
 elif profile=="none":names=set()
 else:
  cats=set(profile.split(","))
  known={c for r in rows for c in r["categories"].split(";")}
  if cats-known:raise RuntimeError("Unknown profile: "+", ".join(sorted(cats-known)))
  names={r["package"] for r in rows if cats.intersection(r["categories"].split(";"))}
 excluded=discover.excluded_packages()
 rejected=set(packages or [])&excluded
 if rejected:raise RuntimeError("Excluded from this release by owner: "+", ".join(sorted(rejected)))
 names.update(packages or [])
 names-=excluded
 if any(not discover.PKG_RE.fullmatch(p) for p in names):raise RuntimeError("Invalid package name")
 return sorted(names,key=lambda p:(p.lower(),p))
def save_selected(state,info):
 discover.atomic_text(state/"r-selected.json",json.dumps(info,indent=2))
def activate_file(state):
 # Use an absolute state path safely encoded as an R string literal.
 state_literal=json.dumps(str(state.resolve()).replace("\\","/"),ensure_ascii=False)
 meta=state/"installation.json"
 local=meta.is_file() and json.loads(meta.read_text(encoding="utf-8")).get("scope")=="project"
 library_line='''if (nzchar(Sys.getenv("RENV_PROJECT"))) stop("renv is active; use that locked environment or restart before explicitly activating Radar.")
.libPaths(c(current, .Library), include.site=FALSE)''' if local else ".libPaths(c(current,.libPaths()))"
 src=f'''state <- {state_literal}
current <- readLines(file.path(state,"current-library.txt"),warn=FALSE)[1]
stopifnot(dir.exists(current))
rv <- paste(R.version$major,strsplit(R.version$minor,".",fixed=TRUE)[[1]][1],sep=".")
if (basename(dirname(current))!=paste0("R-",rv)) stop("R minor version differs; run Omics Package Radar migrate.")
{(HERE/'java.R').read_text(encoding='utf-8')}
{library_line}
message("Omics Package Radar library: ",current)
'''
 discover.atomic_text(state/"activate.R",src)
def backend(r,mode,lib,names,report):
 req=report.with_suffix(".requested.txt");discover.atomic_text(req,"\n".join(names)+"\n")
 env=dict(os.environ);env.update(R_LIBS_USER=str(lib),R_LIBS_SITE="",RADAR_SCRIPTS_DIR=str(HERE))
 result=run([r,"--vanilla",HERE/"manage.R",mode,lib,req,report],env=env)
 if result.returncode or not report.exists():raise RuntimeError(f"R {mode} exited with code {result.returncode}; see {report}.tests.tsv for progress. Active library unchanged.")
 return discover.csv_read(report)
def history(state):return json.loads((state/"promoted.json").read_text(encoding="utf-8")) if (state/"promoted.json").exists() else []
def promote(state,lib,info,report,previous):
 # Pointer is updated only after every namespace in staging passes.
 manifest=report.with_name(report.stem+"-health.csv.snapshot.csv")
 if manifest.exists():shutil.copy2(manifest,lib/".omics-package-radar-manifest.csv")
 record={"path":str(lib.resolve()),"r":info,"report":str(report),"time":stamp(),"previous":str(previous) if previous else None}
 h=history(state);h.append(record)
 discover.atomic_text(state/"promoted.json",json.dumps(h,indent=2))
 save_selected(state,info)
 discover.atomic_text(state/"current-library.txt",str(lib.resolve())+"\n")
 activate_file(state)
def action(state,command,info,profile="none",packages=(),allow_partial=False):
 state.mkdir(parents=True,exist_ok=True)
 cur=active(state);version=info["minor"];r=info["rscript"]
 same=cur is None or cur.parent.name=="R-"+version
 if not same and command!="migrate":raise RuntimeError("R minor version changed. Run migrate with the selected Rscript. Old library is preserved; do not copy old compiled packages.")
 if command=="migrate":
  if not cur:raise RuntimeError("No previous environment; use install")
  if same:raise RuntimeError("Same R minor version: use update instead")
  manifest=cur/".omics-package-radar-manifest.csv"
  if not manifest.exists():raise RuntimeError("Previous active library lacks a version manifest. Export package names first using the old R.")
  names=sorted({x["package"] for x in discover.csv_read(manifest)}|set(select(state,profile,packages)))
 else:names=select(state,profile,packages)
 if command=="check":
  if not cur:raise RuntimeError("No active library; initialize with install")
  report=state/"reports"/(stamp()+"-check.csv")
  rows=backend(r,"check",cur,names,report);print("Health report:",report)
  return 1 if any(x["status"] in BAD for x in rows) else 0
 if command=="update" and not cur:print("No installed environment; catalog only.");return 0
 lock=state/"operation.lock"
 try:fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY)
 except FileExistsError:raise RuntimeError("Another operation holds the lock; inspect the process before removing a stale lock.")
 os.write(fd,str(os.getpid()).encode());os.close(fd)
 lib=state/"libraries"/("R-"+version)/stamp()
 try:
  if command=="install" and cur and names and all((cur/n/"DESCRIPTION").is_file() for n in names):
   report=state/"reports"/(stamp()+"-reuse-check.csv")
   rows=backend(r,"check",cur,names,report)
   if set(names)<={row["package"] for row in rows} and all(row["status"]=="healthy" for row in rows):
    activate_file(state)
    print("Reused existing verified library without copying:",cur,"Report:",report)
    return 0
   print("Current library failed validation; see",report)
   raise RuntimeError("Repair the failed packages before retrying. Active library unchanged.")
  if cur and command!="migrate":shutil.copytree(cur,lib,symlinks=False)
  else:lib.mkdir(parents=True)
  report=state/"reports"/(stamp()+"-"+command+".csv")
  rows=backend(r,"install" if command=="migrate" else command,lib,names,report)
  print("Operation report:",report)
  if command=="plan":shutil.rmtree(lib);return 0
  failures=[x["package"] for x in rows if x["status"] in BAD]
  skipped=[x["package"] for x in rows if x["status"]=="unavailable"]
  if skipped:print("Unavailable in this R/Bioconductor release (skipped):",", ".join(skipped))
  for x in rows:
   if x["status"] in BAD or x.get("detail"):print(x["package"],x["status"],x.get("detail",""),flush=True)
  health=report.with_name(report.stem+"-health.csv")
  allrows=backend(r,"check",lib,[],health)
  unhealthy=[x["package"] for x in allrows if x["status"] in BAD]
  if unhealthy:raise RuntimeError("Staging has failing namespaces: "+", ".join(unhealthy)+". Old library preserved.")
  if (failures or ((command=="migrate" or profile=="starter") and skipped)) and not allow_partial:
   raise RuntimeError("Staging had failures or missing required packages: "+", ".join(failures+skipped)+". Old library preserved.")
  if command in ("install","migrate") and names and not any(x["status"] in {"installed","healthy","updated"} for x in rows):raise RuntimeError("No requested package succeeded; no promotion.")
  promote(state,lib,info,report,cur)
  print("Active library:",lib,"; previous generations retained.")
  return 0
 finally:lock.unlink(missing_ok=True)
def rollback(state,info):
 cur=active(state)
 if not cur:raise RuntimeError("No active library")
 h=history(state);pos=next((i for i in range(len(h)-1,-1,-1) if h[i]["path"]==str(cur.resolve())),len(h))
 for e in reversed(h[:pos]):
  p=Path(e["path"])
  if p.is_dir() and p.parent.name=="R-"+info["minor"]:
   discover.atomic_text(state/"current-library.txt",str(p.resolve())+"\n");save_selected(state,info);activate_file(state);print("Rolled back to",p);return 0
 raise RuntimeError("No earlier successful generation for the selected R minor version. Select the corresponding old R runtime before restoring it.")
def doctor(state,explicit=None,require_schedule=False,require_library=False):
 state.mkdir(parents=True,exist_ok=True)
 import prerequisites
 result={"rstudio":prerequisites.find_studio(),"python":sys.version.split()[0],"python_path":sys.executable,"state":str(state),"free_GB":round(shutil.disk_usage(state).free/1e9,2),"catalog_count":len(discover.csv_read(state/"catalog.csv") or seed_rows()),"active_library":str(active(state) or ""),"scheduler":scheduler.status(state)}
 errors=[]
 try:
  result["selected_R"]=runtime.choose(state,explicit)
  result["all_R_installations"]=runtime.inventory(explicit)
  cur=active(state)
  if cur and cur.parent.name!="R-"+result["selected_R"]["minor"]:errors.append("Managed library requires migration to selected R minor.")
 except RuntimeError as e:errors.append(str(e))
 if require_schedule and not (result["scheduler"].get("registered") and result["scheduler"].get("runner_available",True)):errors.append("Weekly scheduler not verified or its executable/runner path is missing.")
 if require_library and not active(state):errors.append("No promoted managed package library.")
 result["errors"]=errors
 discover.atomic_text(state/"doctor.json",json.dumps(result,indent=2));print(json.dumps(result,indent=2))
 return 1 if errors else 0
def weekly(state,explicit=None,apply=False,fixture=None):
 state.mkdir(parents=True,exist_ok=True)
 result={"started":stamp(),"package_updates_requested":apply,"catalog_status":"unknown","r_release_status":"unknown","package_status":"not_requested"}
 rc=1
 try:
  rc=discover.refresh(state,fixture,7);result["catalog_status"]="ok" if rc==0 else "partial"
  release=runtime.release_report(state,explicit)
  result["r_release_status"]="error" if "source_error" in release else "ok"
  result["new_R_version"]=release.get("latest_stable")
  result["r_update_available"]=release.get("update_available")
  if apply and rc==0:
   if active(state):
    info=runtime.choose(state,explicit)
    result["package_status"]="updated" if action(state,"update",info)==0 else "failed"
   else:result["package_status"]="no_active_library"
  elif apply:result["package_status"]="deferred_partial_catalog"
  return rc
 except Exception as e:
  result["error"]=str(e);result["package_status"]="failed_or_deferred";print("Weekly run:",e,file=sys.stderr);return 1
 finally:
  result["finished"]=stamp();discover.atomic_text(state/"weekly-last-run.json",json.dumps(result,indent=2))
def main():
 if sys.version_info<(3,9):raise RuntimeError("Omics Package Radar requires Python 3.9 or later")
 p=argparse.ArgumentParser(description=__doc__);scope=p.add_mutually_exclusive_group();scope.add_argument("--state",type=Path);scope.add_argument("--project",type=Path);scope.add_argument("--global",dest="force_global",action="store_true");p.add_argument("--rscript");sp=p.add_subparsers(dest="command",required=True)
 for c in ("plan","install","update","check","migrate"):
  s=sp.add_parser(c);choice=s.add_mutually_exclusive_group();choice.add_argument("--profile",default="starter" if c in ("plan","install") else "none");choice.add_argument("--categories",dest="profile");s.add_argument("--package",action="append",default=[]);s.add_argument("--allow-partial",action="store_true")
 s=sp.add_parser("catalog");s.add_argument("--fixture-dir",type=Path);s.add_argument("--skip-leads",action="store_true");s.add_argument("--days",type=int,default=7)
 s=sp.add_parser("weekly");s.add_argument("--apply-updates",action="store_true");s.add_argument("--fixture-dir",type=Path)
 s=sp.add_parser("schedule");s.add_argument("--day",choices=scheduler.DAYS,default="Monday");s.add_argument("--hour",type=int,choices=range(24),default=8);opts=s.add_mutually_exclusive_group();opts.add_argument("--discover-only",action="store_true");opts.add_argument("--auto-update",action="store_true")
 s=sp.add_parser("schedule-test");s.add_argument("--timeout",type=int,default=150)
 s=sp.add_parser("doctor");s.add_argument("--require-library",action="store_true");s.add_argument("--require-schedule",action="store_true")
 for c in ("r-install","r-update"):
  s=sp.add_parser(c);s.add_argument("--manager",choices=["winget","brew","apt","dnf"]);s.add_argument("--apply",action="store_true")
 for c in ("r-info","r-select","schedule-status","unschedule","rollback"):sp.add_parser(c)
 s=sp.add_parser("list");s.add_argument("--query");s.add_argument("--registry",action="store_true");s.add_argument("--categories",action="store_true")
 a=p.parse_args()
 if a.command=="list" and a.categories:print(json.dumps(category_counts(),indent=2));return 0
 state=install_scope.resolve_state(a.state,a.project,a.force_global,source=ROOT,default=DEFAULT)
 if a.command!="r-info":state.mkdir(parents=True,exist_ok=True)
 if a.command=="catalog":return discover.refresh(state,a.fixture_dir,a.days,a.skip_leads)
 if a.command=="list":
  rows=[r for r in (discover.csv_read(state/"catalog.csv") or seed_rows()) if r["package"] not in discover.excluded_packages()]
  registry=discover.csv_read(state/"registry.csv")
  print("Research catalog:",len(rows),"Full registry unique current names:",len({r["package"] for r in registry if r["status"]=="official_index"}),"Active library:",active(state) or "not initialized")
  if a.query:
   q=a.query.casefold()
   matches=[r for r in (registry if a.registry else rows) if q in r["package"].casefold() or q in r.get("categories","").casefold()]
   print(json.dumps(matches,indent=2,ensure_ascii=False))
  else:print("Profiles: starter, core, all, none, "+", ".join(sorted({c for r in seed_rows() for c in r["categories"].split(";")})))
  return 0
 if a.command=="r-info":
  data={"detection_scope":"current_execution_host_only","execution_os":platform.system(),"architecture":platform.machine(),"installed":runtime.inventory(a.rscript)}
  try:data["selected"]=runtime.choose(state,a.rscript)
  except RuntimeError as e:data["selected_error"]=str(e)+" Detection applies only to the computer executing this command, not a remote user device."
  print(json.dumps(data,indent=2));return 0 if data["installed"] else 1
 if a.command=="r-select":
  if not a.rscript:raise RuntimeError("Supply --rscript PATH before r-select")
  d=runtime.choose(state,a.rscript);save_selected(state,d);print(json.dumps(d,indent=2));return 0
 if a.command=="r-update" and not a.apply:
  report=runtime.release_report(state,a.rscript);print(json.dumps(report,indent=2));return 1 if "source_error" in report or "selected_error" in report else 0
 if a.command in ("r-install","r-update"):
  if not a.manager:raise RuntimeError("Specify supported --manager; for manual installation use https://cran.r-project.org/")
  return runtime.apply_runtime_change(a.manager,"install" if a.command=="r-install" else "update",a.apply)
 if a.command=="doctor":return doctor(state,a.rscript,a.require_schedule,a.require_library)
 if a.command=="weekly":return weekly(state,a.rscript,a.apply_updates,a.fixture_dir)
 if a.command=="schedule":
  if a.rscript:save_selected(state,runtime.choose(state,a.rscript))
  meta=state/"installation.json"
  project_state=a.project is not None or (meta.is_file() and json.loads(meta.read_text(encoding="utf-8")).get("scope")=="project")
  apply=not a.discover_only and (not project_state or a.auto_update)
  print(json.dumps(scheduler.schedule(ROOT,state,a.day,a.hour,apply),indent=2))
  s=scheduler.status(state);print(json.dumps(s,indent=2));return 0 if s.get("registered") and s.get("runner_available",True) else 1
 if a.command=="schedule-test":return scheduler_test.test(state,a.timeout)
 if a.command=="schedule-status":print(json.dumps(scheduler.status(state),indent=2));return 0
 if a.command=="unschedule":print("Removed:",scheduler.unschedule(state));return 0
 info=runtime.choose(state,a.rscript)
 if a.command=="rollback":return rollback(state,info)
 return action(state,a.command,info,normalize_profile(a.profile),a.package,a.allow_partial)
if __name__=="__main__":
 try:sys.exit(main())
 except (RuntimeError,OSError) as e:
  print("ERROR:",e,file=sys.stderr);sys.exit(1)
