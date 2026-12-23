#!/usr/bin/env python3
"""Install Omics Package Radar globally or inside an individual research project."""
import argparse,json,os,platform,shutil,subprocess,sys
from pathlib import Path
import manage,runtime,scheduler,install_scope,discover,startup,prerequisites
ROOT=Path(__file__).resolve().parent.parent
def skill_paths(agent,project=None):
 base=install_scope.project_root(project) if project is not None else Path.home()
 paths=[]
 if agent in {"auto","codex","both"}:paths.append(base/".agents/skills/omics-package-radar")
 if agent in {"claude","both"} or (agent=="auto" and ((base/".claude").exists() or (project is not None and (Path.home()/".claude").exists()))):
  paths.append(base/".claude/skills/omics-package-radar")
 return [install_scope.contained(p,base) if project is not None else p for p in paths]
def register_skill(source,agent,project=None,state=None):
 paths=skill_paths(agent,project);results=[]
 for dest in paths:
  if dest.exists() and not (dest/install_scope.INSTALL_MARKER).exists() and dest.resolve()!=source.resolve():
   raise RuntimeError("An existing unmanaged skill has the same path; move or review it first: "+str(dest))
 for dest in paths:
  dest.mkdir(parents=True,exist_ok=True)
  if source.resolve()!=dest.resolve():
   for name in ("SKILL.md","README.md","LICENSE","VERSION","TROUBLESHOOTING.md","Check-R.R","install.cmd","install.ps1","install.sh"):
    if (source/name).is_file():shutil.copy2(source/name,dest/name)
   for name in ("scripts","references","agents"):
    shutil.copytree(source/name,dest/name,dirs_exist_ok=True,ignore=shutil.ignore_patterns("__pycache__","*.pyc"))
  metadata={"scope":"project" if project is not None else "global","state":"../../../.omics-package-radar" if project is not None else str(state or manage.DEFAULT)}
  discover.atomic_text(dest/install_scope.INSTALL_MARKER,json.dumps(metadata,indent=2))
  results.append(str(dest))
 return results
def invoke(installed,state,rscript,*args):
 cmd=[sys.executable,str(installed/"scripts/manage.py"),"--state",str(state)]
 if rscript:cmd+=["--rscript",rscript]
 return subprocess.run(cmd+list(args)).returncode
def explain_failure(state):
    reports=sorted((state/"reports").glob("*-install.csv"))
    if not reports:
        print("No completed install report. Check R, BiocManager and network access.",flush=True)
        return
    f=reports[-1]
    health=f.with_name(f.stem+"-health.csv")
    selected=discover.csv_read(f)
    checked=discover.csv_read(health) if health.is_file() else []
    issues={r["package"]:r for r in selected+checked if r["status"] in manage.BAD or r["status"]=="unavailable"}
    print("Selected:",len(selected)," | Full library check:", "finished" if checked else "incomplete",flush=True)
    for name,row in sorted(issues.items()):
        detail=" ".join(row.get("detail","").split())
        print(" -", name,row["status"],detail[:350],flush=True)
    print("Installation report:",f,flush=True)
    if not checked:print("If R ran out of memory, set RADAR_CHECK_BATCH=20 and use scripts/recover.py on an inactive first install.",flush=True)
    if not manage.active(state) and json.loads((state/"installation.json").read_text(encoding="utf-8")).get("scope")=="global":
        print("First install recovery after fixing dependencies: python scripts/recover.py --state "+json.dumps(str(state).replace(chr(92),"/"))+" --generation "+f.stem.split("-")[0]+" --register-startup",flush=True)
    print("Windows: check matching Rtools for compiled packages, and a 64-bit JDK for rJava. See TROUBLESHOOTING.md.",flush=True)

def main(argv=None):
 argv=list(sys.argv[1:] if argv is None else argv)
 if argv in (["--gui"],["--interactive"]) or (not argv and sys.stdin.isatty()):
  if argv!=["--interactive"]:
   import install_gui
   try:argv=install_gui.collect()
   except install_gui.GUIUnavailable as exc:
    print("Graphical installer unavailable; opening text menu / 图形界面不可用，使用文字菜单:",exc)
    import install_menu
    argv=install_menu.collect()
  else:
   import install_menu
   argv=install_menu.collect()
  if argv is None:return 0
 elif "--interactive" in argv or "--gui" in argv:
  raise RuntimeError("Run --gui or --interactive alone, or use explicit command-line options.")
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument("--interactive",action="store_true",help="Open the text-menu installer (use by itself)")
 p.add_argument("--gui",action="store_true",help="Open the graphical category picker (use by itself)")
 scope=p.add_mutually_exclusive_group();scope.add_argument("--global",dest="force_global",action="store_true",help="Install to the user's global Radar state (default)");scope.add_argument("--project",type=Path,help="Install to an existing project directory");scope.add_argument("--state",type=Path,help="Custom global state directory")
 p.add_argument("--rscript");profiles=p.add_mutually_exclusive_group();profiles.add_argument("--profile",default="starter");profiles.add_argument("--categories",dest="profile",help="Comma-separated scientific categories, e.g. single-cell,variant-calling");p.add_argument("--package",action="append",default=[])
 p.add_argument("--agent",choices=["auto","codex","claude","both","none"],default="auto")
 p.add_argument("--no-r-startup",action="store_true",help="Do not register the shared Radar library in the R user startup profile")
 p.add_argument("--list-categories",action="store_true");p.add_argument("--dry-run",action="store_true")
 p.add_argument("--skill-only",action="store_true",help="Install skill instructions and local CLI only, without R or network setup")
 p.add_argument("--no-schedule",action="store_true");p.add_argument("--no-packages",action="store_true");p.add_argument("--skip-catalog",action="store_true")
 sched=p.add_mutually_exclusive_group();sched.add_argument("--discover-only",action="store_true");sched.add_argument("--auto-update",action="store_true",help="Enable automatic package updates (opt-in for projects)")
 p.add_argument("--tools-only",action="store_true",help="Only set up prerequisites without changing any package library or schedule")
 p.add_argument("--check-tools",action="store_true",help="Report Python, R and RStudio without installing anything")
 p.add_argument("--install-missing",action="store_true",help="Install missing R and RStudio using the OS package manager")
 p.add_argument("--no-rstudio",action="store_true",help="R only, do not install RStudio Desktop")
 p.add_argument("--install-r",choices=["winget","brew","apt","dnf"])
 p.add_argument("--day",choices=scheduler.DAYS,default="Monday");p.add_argument("--hour",type=int,choices=range(24),default=8)
 a=p.parse_args(argv)
 if sys.version_info<(3,9):raise RuntimeError("Python 3.9+ required")
 if a.list_categories:print(json.dumps(manage.category_counts(),indent=2));return 0
 project=install_scope.project_root(a.project) if a.project is not None else None
 state=install_scope.project_state(project) if project is not None else Path(a.state or manage.DEFAULT).expanduser().resolve()
 if a.check_tools:return prerequisites.check(state,a.rscript)
 if a.tools_only:
  if a.dry_run:return prerequisites.check(state,a.rscript)
  prerequisites.ensure(state,a.rscript,a.install_r,a.install_missing,a.no_rstudio)
  return 0
 if a.skill_only and a.install_missing:raise RuntimeError("Use --install-missing only for package installation.")
 profile=manage.normalize_profile(a.profile)
 names=manage.select(state,profile,a.package)
 if a.skill_only:
  names=[]
  if a.install_r or a.auto_update:raise RuntimeError("--skill-only cannot install R or enable package updates.")
  a.no_packages=a.skip_catalog=a.no_schedule=True
 discover_only=a.discover_only or (project is not None and not a.auto_update)
 spec={"scope":"project" if project is not None else "global","state":str(state),"profile":profile,
       "selected_seed_packages":len(names),"requested_packages":names,
       "skill_paths":[str(x) for x in skill_paths(a.agent,project)],
       "skill_only":a.skill_only,"install_packages":not a.no_packages,
       "scheduler":"disabled" if a.no_schedule else "weekly-discovery" if discover_only else "weekly-update"}
 if a.dry_run:print(json.dumps(spec,indent=2));return 0
 if not a.skill_only:
  tools=prerequisites.ensure(state,a.rscript,a.install_r,a.install_missing,a.no_rstudio)
  info=tools["R"]
 state.mkdir(parents=True,exist_ok=True)
 if not a.skill_only:discover.atomic_text(state/"tools.json",json.dumps(tools,indent=2))
 # Never edit the project's .Rprofile, renv file, or root .gitignore.
 if project is not None and not (state/".gitignore").exists():discover.atomic_text(state/".gitignore","*\n")
 meta={k:v for k,v in spec.items() if k not in {"requested_packages","skill_paths","state"}}
 discover.atomic_text(state/"installation.json",json.dumps(meta,indent=2))
 runner=scheduler.copy_runtime(ROOT,state)
 if a.agent!="none":print("Agent skill path(s):",register_skill(ROOT,a.agent,project,state))
 if a.skill_only:
  print("Skill and local CLI installed (R, packages and scheduling were not checked):",state);return 0
 print("Detected R:",json.dumps(info,indent=2))
 manage.save_selected(state,info)
 if not a.skip_catalog:
  status=invoke(runner,state,info["rscript"],"catalog","--skip-leads")
  if status:print("Initial catalog refresh partial; cached seed retained. Weekly discovery can retry.")
 if not a.no_packages:
  args=["install","--profile",profile]
  for pkg in a.package:args+=["--package",pkg]
  rc=invoke(runner,state,info["rscript"],*args)
  if rc:explain_failure(state)
  if rc:raise RuntimeError("Package setup did not complete successfully. See "+str(state/"reports")+" for package status and missing dependencies. Check Java and Rtools for packages that need them. Weekly updates not yet enabled.")
 if not a.no_packages and project is None and a.state is None and not a.no_r_startup:
  try:
   registration=startup.register(state,info)
   if registration["registered"]:registration["verified"]=startup.verify_startup(state,info)
  except (OSError,ValueError) as err:
   registration={"registered":False,"reason":str(err)}
  discover.atomic_text(state/"r-startup.json",json.dumps(registration,indent=2))
  print("R startup registration:",json.dumps(registration,ensure_ascii=False))
  if not registration["registered"]:print("Use the printed activate.R path explicitly; no existing R profile was replaced.")
 if not a.no_schedule:
  cmd=["schedule","--day",a.day,"--hour",str(a.hour)]
  if discover_only:cmd.append("--discover-only")
  elif a.auto_update:cmd.append("--auto-update")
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
