"""Read-only inventory and consent-based installation of desktop prerequisites."""
import json, os, platform, shutil, subprocess, sys
from pathlib import Path
import runtime

POSIT = "https://posit.co/download/rstudio-desktop/"
CRAN = "https://cran.r-project.org/"
def studio_candidates():
    system = platform.system()
    custom=os.getenv("RADAR_RSTUDIO")
    if custom and Path(custom).name.lower() in {"rstudio","rstudio.exe"}:yield Path(custom).expanduser()
    if system == "Windows":
        for key in ("ProgramFiles","ProgramW6432","ProgramFiles(x86)","LOCALAPPDATA"):
            if not os.getenv(key): continue
            root = Path(os.environ[key])
            for base in (root,root/"Programs"):
                for name in ("RStudio","Posit/RStudio"):
                    yield base/name/"rstudio.exe"
                    yield base/name/"bin/rstudio.exe"
        import winreg
        for hive in (winreg.HKEY_CURRENT_USER,winreg.HKEY_LOCAL_MACHINE):
            for view in (winreg.KEY_WOW64_64KEY,winreg.KEY_WOW64_32KEY):
                try:
                    with winreg.OpenKey(hive,r"Software\Microsoft\Windows\CurrentVersion\App Paths\rstudio.exe",0,winreg.KEY_READ|view) as key:
                        yield Path(winreg.QueryValue(key,None).strip('"'))
                except OSError: pass
    elif system == "Darwin":
        for root in (Path("/Applications"),Path.home()/"Applications"):
            yield root/"RStudio.app/Contents/MacOS/RStudio"
    else:
        for directory in ("/usr/bin","/usr/lib/rstudio","/usr/lib/rstudio/bin","/opt/rstudio","/opt/rstudio/bin","/usr/local/bin"):
            yield Path(directory)/"rstudio"
    path=shutil.which("rstudio")
    if path: yield Path(path)

def find_studio():
    return next((str(p.resolve()) for p in studio_candidates() if p.is_file() and os.access(p,os.X_OK)),None)

def inventory(state,explicit=None):
    try: r=runtime.choose(state,explicit)
    except RuntimeError as err:
        if explicit: raise
        r=None
    return {"Python":{"version":platform.python_version(),"executable":sys.executable},
            "R":r,"RStudio":find_studio()}

def manager():
    for tool in {"Windows":["winget"],"Darwin":["brew"],"Linux":["apt","dnf"]}.get(platform.system(),[]):
        if shutil.which(tool):return tool
    return None

def studio_command(tool):
    if tool=="winget":return ["winget","install","--id","Posit.RStudio","--exact","--source","winget"]
    if tool=="brew":return ["brew","install","--cask","rstudio"]
    if tool in ("apt","dnf"):
        return ([] if os.geteuid()==0 else ["sudo"])+[tool,"install","rstudio"]
    return None

def ask_install(prompt,interactive):
    if not interactive:
        return False
    try:
        return input(prompt).strip().lower() in ("y","yes")
    except EOFError:
        return False

def ensure(state,explicit=None,install_r=None,install_missing=False,skip_studio=False,interactive=None):
    seen=inventory(state,explicit)
    tool=manager()
    if interactive is None: interactive=sys.stdin.isatty()
    print("Python",seen["Python"]["version"],sys.executable)
    if not seen["R"]:
        use=install_r or tool
        if not use: raise RuntimeError("No compatible system package manager. Install R: "+CRAN)
        if not (install_r or install_missing or ask_install("Install R via "+use+"? [y/N] ",interactive)):
            raise RuntimeError("R is required. Install R from "+CRAN+" or use --install-missing.")
        runtime.apply_runtime_change(use,"install",True)
        seen["R"]=runtime.choose(state)
    print("R",seen["R"]["version"],seen["R"]["rscript"])
    if not seen["RStudio"] and not skip_studio:
        cmd=studio_command(tool)
        consent=install_missing or (cmd and ask_install("RStudio Desktop missing. Install via "+tool+"? [y/N] ",interactive))
        if consent:
            if not cmd:raise RuntimeError("No installer available for RStudio Desktop. "+POSIT)
            if cmd[0]=="sudo" and not interactive:
                raise RuntimeError("An interactive terminal is required for sudo. "+POSIT)
            print("Installing RStudio Desktop:",subprocess.list2cmdline(cmd),flush=True)
            result=subprocess.run(cmd)
            seen["RStudio"]=find_studio()
            if result.returncode or not seen["RStudio"]:
                raise RuntimeError("RStudio Desktop could not be verified after installation. See "+POSIT+" or rerun with --no-rstudio for R only.")
        else: print("RStudio Desktop not installed. Continuing in R-only mode. "+POSIT)
    if seen["RStudio"]: print("RStudio Desktop",seen["RStudio"])
    return seen

def check(state,explicit=None):
    result=inventory(state,explicit)
    print(json.dumps(result,ensure_ascii=False,indent=2))
    return 0 if all(result.values()) else 1
