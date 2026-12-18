#!/usr/bin/env python3
"""Install Omics Package Radar's skill, local runner, starter library, and recurring maintenance."""
import argparse,json,os,platform,shutil,subprocess,sys
from pathlib import Path
import manage,runtime,scheduler
ROOT=Path(__file__).resolve().parent.parent
def register_skill(source,agent):
 paths=[]
 if agent in {"auto","codex","both"}:paths.append(Path.home()/".agents/skills/omics-package-radar")
 if agent in {"claude","both"} or (agent=="auto" and (Path.home()/".claude").exists()):paths.append(Path.home()/".claude/skills/omics-package-radar")
 results=[]
 for dest in paths:
  if dest.exists() and not (dest/".omics-package-radar-installed").exists() and dest.resolve()!=source.resolve():
   raise RuntimeError("An existing unmanaged skill has the same path; move or review it first: "+str(dest))
  dest.mkdir(parents=True,exist_ok=True)
  if source.resolve()!=dest.resolve():
   for name in ("SKILL.md","README.md","LICENSE"):
    shutil.copy2(source/name,dest/name)
   for name in ("scripts","references","agents"):
    shutil.copytree(source/name,dest/name,dirs_exist_ok=True,ignore=shutil.ignore_patterns("__pycache__","*.pyc"))
  (dest/".omics-package-radar-installed").write_text("Omics Package Radar 1.0\n",encoding="utf-8")
  results.append(str(dest))
 return results
def choose_manager():
 if os.name=="nt" and shutil.which("winget"):return "winget"
 if platform.system()=="Darwin" and shutil.which("brew"):return "brew"
 if platform.system()=="Linux":
  for p in ("apt","dnf"):
   if shutil.which(p):return p
 return None
def invoke(installed,state,rscript,*args):
 cmd=[sys.executable,str(installed/"scripts/manage.py"),"--state",str(state)]
 if rscript:cmd+=["--rscript",rscript]
 return subprocess.run(cmd+list(args)).returncode
def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument("--state",type=Path,default=manage.DEFAULT);p.add_argument("--rscript");p.add_argument("--profile",default="starter")
 p.add_argument("--agent",choices=["auto","codex","claude","both","none"],default="auto")
 p.add_argument("--no-schedule",action="store_true");p.add_argument("--no-packages",action="store_true");p.add_argument("--skip-catalog",action="store_true")
 p.add_argument("--discover-only",action="store_true");p.add_argument("--install-r",choices=["winget","brew","apt","dnf"])
 p.add_argument("--day",choices=scheduler.DAYS,default="Monday");p.add_argument("--hour",type=int,choices=range(24),default=8)
 a=p.parse_args()
 if sys.version_info<(3,9):raise RuntimeError("Python 3.9+ required")
 state=a.state.expanduser().resolve();state.mkdir(parents=True,exist_ok=True)
 runner=scheduler.copy_runtime(ROOT,state)
 if a.agent!="none":print("Agent skill path(s):",register_skill(ROOT,a.agent))
 info=None
 try:info=runtime.choose(state,a.rscript)
 except RuntimeError as err:
  manager=a.install_r
  if not manager and sys.stdin.isatty():
   candidate=choose_manager()
   if candidate:
    response=input(f"R was not found. Install R using {candidate}? This may need administrator permissions [y/N]: ")
    if response.lower() in {"y","yes"}:manager=candidate
  if manager:
   runtime.apply_runtime_change(manager,"install",True);info=runtime.choose(state,a.rscript)
  else:
   raise RuntimeError(str(err)+"\nInstall from https://cran.r-project.org/ then rerun the installer.")
 print("Detected R:",json.dumps(info,indent=2))
 manage.save_selected(state,info)
 if not a.skip_catalog:
  status=invoke(runner,state,info["rscript"],"catalog","--skip-leads")
  if status:print("Initial catalog refresh partial; cached seed retained. Weekly discovery can retry.")
 if not a.no_packages:
  rc=invoke(runner,state,info["rscript"],"install","--profile",a.profile)
  if rc:raise RuntimeError("Package setup did not complete successfully. Read the report and rerun after resolving dependency/network errors. Weekly updates not yet enabled.")
 if not a.no_schedule:
  cmd=["schedule","--day",a.day,"--hour",str(a.hour)]
  if a.discover_only:cmd.append("--discover-only")
  if invoke(runner,state,info["rscript"],*cmd):raise RuntimeError("Scheduler registration could not be verified. The runner/skill are installed; manually repair or enable scheduler.")
 doctor=["doctor"]
 if not a.no_packages:doctor.append("--require-library")
 if not a.no_schedule:doctor.append("--require-schedule")
 code=invoke(runner,state,info["rscript"],*doctor)
 if code:raise RuntimeError("Installation completed only partially: final doctor reported errors.")
 print("\nOmics Package Radar ready:",state)
 print("Use RStudio: source("+repr(str(state/"activate.R").replace("\\","/"))+")" if not a.no_packages else "No package library installed (requested).")
 print("CLI:",sys.executable,runner/"scripts/manage.py","--state",state)
 return 0
if __name__=="__main__":
 try:sys.exit(main())
 except (RuntimeError,OSError) as exc:print("SETUP NOT COMPLETE:",exc,file=sys.stderr);sys.exit(1)
