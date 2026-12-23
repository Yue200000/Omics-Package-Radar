"""Non-destructive, R-user-profile registration of a validated shared library."""
import json, os, shutil, tempfile
from pathlib import Path

START=b"# >>> Omics Package Radar managed startup >>>"
END=b"# <<< Omics Package Radar managed startup <<<"

def register(state, info):
    """Preserve existing bytes, back up changes, and refuse ambiguous/custom profiles."""
    if info.get("user_profile"):
        return {"registered":False,"reason":"R_PROFILE_USER is set; use the printed activate.R path in that profile explicitly."}
    home=Path(info.get("user_home") or Path.home()).expanduser()
    if not home.is_dir():
        return {"registered":False,"reason":"R user home does not exist."}
    profile=home/".Rprofile"
    if profile.is_symlink() or (profile.exists() and not profile.is_file()):
        return {"registered":False,"reason":"R user profile is not a regular file; left unchanged."}
    original=profile.read_bytes() if profile.exists() else b""
    if START in original or END in original:
        if original.count(START)!=1 or original.count(END)!=1 or original.index(START)>original.index(END):
            return {"registered":False,"reason":"Malformed Radar profile markers; left unchanged."}
        start=original.index(START); end=original.index(END)+len(END)
        base=original[:start]; tail=original[end:]
    else:
        base=original+(b"\n" if original and not original.endswith(b"\n") else b"");tail=b"\n"
    target=json.dumps(str((state/"activate.R").resolve()).replace("\\","/"),ensure_ascii=False)
    # Respect frozen renv projects and avoid fatal errors when R is upgraded or Radar removed.
    body=(f'\nlocal({{\n  radar <- {target}\n  if (!nzchar(Sys.getenv("RENV_PROJECT")) && !file.exists("renv.lock") && !file.exists("renv/activate.R") && file.exists(radar)) {{\n    tryCatch(sys.source(radar, envir=environment()), error=function(e) message("Omics Package Radar not activated: ", conditionMessage(e)))\n  }}\n}})\n').encode("utf-8")
    updated=base+START+body+END+tail
    if updated!=original:
        if profile.exists():
            backup=state/"r-profile-before-radar.backup"
            if not backup.exists():shutil.copy2(profile,backup)
        fd,tmp=tempfile.mkstemp(prefix=".radar-profile-",dir=home)
        try:
            with os.fdopen(fd,"wb") as f:f.write(updated)
            if profile.exists():shutil.copymode(profile,tmp)
            os.replace(tmp,profile)
        finally:
            Path(tmp).unlink(missing_ok=True)
    return {"registered":True,"profile":str(profile),"activation":str(state/"activate.R")}
def verify_startup(state,info):
    """Confirm automatic activation in a new R process, outside projects."""
    import subprocess
    expected=(state/"current-library.txt").read_text(encoding="utf-8").strip()
    env=dict(os.environ)
    env.pop("RENV_PROJECT",None)
    env["RADAR_EXPECTED_LIB"]=expected
    expr='stopifnot(identical(normalizePath(.libPaths()[1],winslash="/"),normalizePath(Sys.getenv("RADAR_EXPECTED_LIB"),winslash="/")));cat("RADAR_PROFILE_OK")'
    with tempfile.TemporaryDirectory() as tmp:
        result=subprocess.run([info["rscript"],"--no-restore","-e",expr],cwd=tmp,env=env,timeout=90,capture_output=True,text=True,errors="replace")
    if result.returncode or "RADAR_PROFILE_OK" not in result.stdout:
        raise RuntimeError("New R session did not activate the selected library. Run source() on "+str(state/"activate.R")+" and inspect your R startup profile. "+result.stderr[-500:])
    return True
