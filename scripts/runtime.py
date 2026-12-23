"""Portable R runtime discovery, inventory and explicit OS-package-manager adapters."""
import json,os,platform,re,shutil,subprocess,sys,urllib.request
from pathlib import Path
CRAN="https://cran.r-project.org/banner.shtml"
def version_tuple(v):return tuple(int(x) for x in re.findall(r"\d+",str(v)))
def minor(v):return ".".join(str(x) for x in version_tuple(v)[:2])
def _candidate_paths():
 yield from (Path(x) for x in (shutil.which("Rscript"),shutil.which("Rscript.exe")) if x)
 for env in ("R_HOME","CONDA_PREFIX"):
  if os.environ.get(env):
   b=Path(os.environ[env]);yield b/"bin"/("Rscript.exe" if os.name=="nt" else "Rscript")
   yield b/"bin"/"x64"/"Rscript.exe"
   yield b/"Scripts"/"Rscript.exe"
 if os.name=="nt":
  roots=[Path(os.getenv("ProgramFiles",r"C:\Program Files"))/"R",
         Path(os.getenv("ProgramFiles(x86)",r"C:\Program Files (x86)"))/"R",
         Path(os.getenv("LOCALAPPDATA",""))/"Programs"/"R",
         Path(os.getenv("LOCALAPPDATA",""))/"R"]
  try:
   import winreg
   for hive in (winreg.HKEY_CURRENT_USER,winreg.HKEY_LOCAL_MACHINE):
    for key in (r"SOFTWARE\R-core\R",r"SOFTWARE\WOW6432Node\R-core\R"):
     try:
      with winreg.OpenKey(hive,key) as k:
       for sub in [None]+[winreg.EnumKey(k,i) for i in range(winreg.QueryInfoKey(k)[0])]:
        try:
         kk=k if sub is None else winreg.OpenKey(k,sub)
         value=winreg.QueryValueEx(kk,"InstallPath")[0];roots.append(Path(value))
         if sub is not None:kk.Close()
        except OSError:pass
     except OSError:pass
  except ImportError:pass
  for root in roots:
   for b in [root]+list(root.glob("R-*")):
    yield b/"bin"/"Rscript.exe";yield b/"bin"/"x64"/"Rscript.exe"
 else:
  for p in ("/usr/bin/Rscript","/usr/local/bin/Rscript","/opt/homebrew/bin/Rscript","/usr/lib/R/bin/Rscript","/Library/Frameworks/R.framework/Resources/bin/Rscript"):
   yield Path(p)
  for root in (Path("/opt/R"),Path("/Library/Frameworks/R.framework/Versions"),Path("/opt/homebrew/Cellar/r"),Path("/usr/local/Cellar/r")):
   if root.exists():
    for b in root.iterdir():
     yield b/"bin"/"Rscript";yield b/"Resources"/"bin"/"Rscript";yield b/"lib"/"R"/"bin"/"Rscript"
PROBE='''emit <- function(k,x) cat(k,"\\t",paste(x,collapse="|"),"\\n",sep="")
emit("version",as.character(getRversion()))
emit("r_home",R.home())
emit("user_home",path.expand("~"))
emit("user_profile",Sys.getenv("R_PROFILE_USER"))
emit("platform",R.version$platform)
emit("system_library",.Library)
emit("site_libraries",.Library.site)
emit("library_paths",.libPaths())
emit("user_library",Sys.getenv("R_LIBS_USER"))
'''
def probe(path):
 p=Path(path).expanduser().resolve()
 if not p.is_file():return None
 try:
  result=subprocess.run([str(p),"--vanilla","-e",PROBE],capture_output=True,text=True,errors="replace",timeout=30)
  if result.returncode:return None
  d={"rscript":str(p)}
  for line in result.stdout.splitlines():
   if "\t" in line:
    k,v=line.split("\t",1);d[k]=v
  if not re.fullmatch(r"\d+\.\d+\.\d+",d.get("version","")):return None
  d["minor"]=minor(d["version"]);d["library_paths"]=d.get("library_paths","").split("|")
  return d
 except (OSError,subprocess.TimeoutExpired):return None
def inventory(extra=None):
 seen=set();out=[]
 for p in ([Path(extra)] if extra else [])+list(_candidate_paths()):
  try:key=str(p.expanduser().resolve())
  except OSError:continue
  if os.name=="nt":key=key.lower()
  if key in seen:continue
  seen.add(key);v=probe(p)
  if v:out.append(v)
 return sorted(out,key=lambda x:version_tuple(x["version"]),reverse=True)
def choose(state,explicit=None):
 if explicit:
  candidate=shutil.which(explicit) or explicit
  result=probe(candidate)
  if not result:raise RuntimeError("Specified Rscript is invalid or could not be run: "+str(candidate))
  return result
 config=state/"r-selected.json"
 if config.exists():
  try:
   saved=json.loads(config.read_text(encoding="utf-8"))
   result=probe(saved["rscript"])
   if result:return result
  except (ValueError,KeyError,OSError):pass
 found=inventory()
 if found:return found[0]
 raise RuntimeError("Rscript not found. Run r-info; install R from CRAN or use r-install --manager <supported manager> --apply.")
def latest_release(html=None):
 if html is None:
  req=urllib.request.Request(CRAN,headers={"User-Agent":"Omics Package Radar/1.0"})
  with urllib.request.urlopen(req,timeout=25) as h:html=h.read(2_000_000).decode("utf-8",errors="replace")
 versions=re.findall(r"R-(\d+\.\d+\.\d+)\.tar\.gz",html)
 if not versions:raise RuntimeError("Could not parse a stable R release from official CRAN")
 return max(versions,key=version_tuple)
def release_report(state,explicit=None,html=None):
 from discover import atomic_text
 from datetime import datetime,timezone
 rows=inventory(explicit);report={"checked_at":datetime.now(timezone.utc).isoformat(),"installed":rows,"source":CRAN}
 try:
  release=latest_release(html);report["latest_stable"]=release
  try:
   selected=choose(state,explicit);report["selected"]=selected
   report["update_available"]=version_tuple(release)>version_tuple(selected["version"])
  except RuntimeError as e:report["selected_error"]=str(e)
 except Exception as e:report["source_error"]=str(e)
 atomic_text(state/"r-release.json",json.dumps(report,indent=2));return report
def manager_command(manager,operation):
 # Explicitly selected, trusted OS package manager only; never add repositories or curl arbitrary installers.
 manager=manager.lower()
 if operation not in {"install","update"}:raise ValueError("Invalid operation")
 if manager=="winget" and os.name=="nt":
  return ["winget","install" if operation=="install" else "upgrade","--id","RProject.R","--exact","--source","winget"]
 if manager=="brew" and platform.system()=="Darwin":
  return ["brew","install","--cask","r-app"] if operation=="install" else ["brew","upgrade","r"]
 if manager in {"apt","dnf"} and platform.system()=="Linux":
  prefix=[] if hasattr(os,"geteuid") and os.geteuid()==0 else ["sudo"]
  if manager=="apt":return prefix+["apt","install"]+(["--only-upgrade"] if operation=="update" else [])+["r-base","r-base-dev"]
  return prefix+["dnf","install" if operation=="install" else "upgrade","R","R-devel"]
 raise RuntimeError("Manager is not supported on this OS. Use official CRAN installer or your administrator.")
def apply_runtime_change(manager,operation,apply=False):
 cmd=manager_command(manager,operation)
 print("OS package manager command:",subprocess.list2cmdline(cmd))
 if not apply:print("Preview only; pass --apply to approve this system-level change.");return 0
 if shutil.which(cmd[0]) is None:raise RuntimeError("Package manager/privilege tool missing: "+cmd[0])
 if not sys.stdin.isatty() and cmd[0]=="sudo":raise RuntimeError("Run interactive OS upgrade in a terminal; elevation may be required.")
 result=subprocess.run(cmd)
 if result.returncode:raise RuntimeError("OS package manager did not report success; consult its output. No R library was migrated.")
 print("Run r-info again and select the intended R runtime. If the R minor version changed, run migrate. OS package upgrades may not preserve the old interpreter.")
 return 0
