"""Real R startup test using a temporary profile, not the runner's user profile."""
import os, subprocess, sys
from pathlib import Path
from tempfile import TemporaryDirectory
import manage, runtime, startup
state=Path(sys.argv[1]).resolve()
info=runtime.choose(state)
with TemporaryDirectory() as t:
    home=Path(t)
    profile=home/".Rprofile"
    profile.write_text("# existing settings\noptions(radar_test=TRUE)\n",encoding="utf-8")
    assert startup.register(state,{**info,"user_home":str(home),"user_profile":""})["registered"]
    env=dict(os.environ);env.update(R_PROFILE_USER=str(profile),RENV_PROJECT="")
    expected=manage.active(state)
    subprocess.run([info["rscript"],"--no-site-file","--no-restore","-e",
        'stopifnot(isTRUE(getOption("radar_test"))); stopifnot(requireNamespace("limma",quietly=TRUE)); stopifnot(requireNamespace("MASS",quietly=TRUE)); stopifnot(normalizePath(dirname(getNamespaceInfo(asNamespace("MASS"),"path")),winslash="/")==normalizePath(.libPaths()[1],winslash="/")); cat(normalizePath(.libPaths()[1],winslash="/"))'],
        env=env,cwd=home,check=True)
    # Verify from a clean process that the global managed library really precedes other R libraries.
    out=subprocess.check_output([info["rscript"],"--no-site-file","--no-restore","-e",
        'cat(normalizePath(.libPaths()[1],winslash="/"))'],env=env,cwd=home,text=True)
    assert Path(out.strip()).resolve()==expected.resolve(),(out,expected)
    print("Real R user startup and namespace activation passed.")
