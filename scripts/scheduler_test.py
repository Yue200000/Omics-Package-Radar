"""One-shot native scheduler test. Writes a harmless marker at a scheduled time, then cleans up."""
import datetime as dt,json,os,platform,plistlib,shlex,shutil,subprocess,sys,time,uuid
from pathlib import Path
from discover import atomic_text
import scheduler

def run(cmd,**kwargs):return subprocess.run([str(x) for x in cmd],check=False,**kwargs)
def unitarg(s):return '"'+str(s).replace("\\","\\\\").replace('"','\\"').replace("%","%%")+'"'
def test(state,timeout=150):
 state=state.resolve();state.mkdir(parents=True,exist_ok=True)
 name="omics-radar-selftest-"+uuid.uuid4().hex[:10];folder=state/"scheduler-selftest";folder.mkdir(exist_ok=True)
 marker=folder/(name+".json");system=platform.system();backend=None;cleanup=None;registered=False;error=None
 # The command writes a unique, local timestamp only. No package install or user data access.
 code="import datetime,json,pathlib,sys; pathlib.Path(sys.argv[1]).write_text(json.dumps({'token':sys.argv[2],'fired_at':datetime.datetime.now(datetime.timezone.utc).isoformat()}),encoding='utf-8')"
 cmd=[sys.executable,"-c",code,str(marker),name]
 started=time.monotonic();fired=None;cleaned=False
 try:
  if system=="Windows":
   backend="windows-task"
   def ps(x):return "'"+str(x).replace("'","''")+"'"
   def remove():
    r=run(["powershell.exe","-NoProfile","-NonInteractive","-Command",f"Unregister-ScheduledTask -TaskName {ps(name)} -Confirm:$false -ErrorAction SilentlyContinue"],capture_output=True,text=True)
    return r.returncode==0
   cleanup=remove
   argline=subprocess.list2cmdline(cmd[1:])
   # A genuine timed trigger (not Start-ScheduledTask).
   script=f"$ErrorActionPreference='Stop'; $a=New-ScheduledTaskAction -Execute {ps(cmd[0])} -Argument {ps(argline)} -WorkingDirectory {ps(state)}; $t=New-ScheduledTaskTrigger -Once -At (Get-Date).AddSeconds(45); Register-ScheduledTask -TaskName {ps(name)} -Action $a -Trigger $t -Force"
   r=run(["powershell.exe","-NoProfile","-NonInteractive","-Command",script],capture_output=True,text=True)
   if r.returncode:raise RuntimeError("Unable to register test task: "+r.stderr.strip())
   registered=True
  elif system=="Darwin":
   backend="launchd"
   dir=Path.home()/"Library/LaunchAgents";dir.mkdir(parents=True,exist_ok=True);plist=dir/(name+".plist");domain=f"gui/{os.getuid()}"
   with plist.open("wb") as f:plistlib.dump({"Label":name,"ProgramArguments":cmd,"StartInterval":5,"WorkingDirectory":str(state)},f)
   def remove():
    r=run(["launchctl","bootout",domain,str(plist)],capture_output=True,text=True);plist.unlink(missing_ok=True)
    return r.returncode==0
   cleanup=remove
   r=run(["launchctl","bootstrap",domain,str(plist)],capture_output=True,text=True)
   if r.returncode:raise RuntimeError("LaunchAgent requires logged-in GUI domain: "+r.stderr.strip())
   registered=True
  else:
   persistent=scheduler.status(state)
   # When a weekly job exists, exercise the same backend rather than a different scheduler.
   can_systemd=persistent.get("backend")!="cron" and bool(shutil.which("systemctl")) and run(["systemctl","--user","show-environment"],capture_output=True).returncode==0
   if can_systemd:
    backend="systemd-user";dir=Path.home()/".config/systemd/user";dir.mkdir(parents=True,exist_ok=True)
    service=dir/(name+".service");timer=dir/(name+".timer")
    service.write_text("[Unit]\nDescription=Omics Package Radar self-test\n[Service]\nType=oneshot\nExecStart="+" ".join(unitarg(x) for x in cmd)+"\n",encoding="utf-8")
    timer.write_text("[Unit]\nDescription=Omics Package Radar timed self-test\n[Timer]\nOnActiveSec=5s\nAccuracySec=1s\n",encoding="utf-8")
    def remove():
     r=run(["systemctl","--user","stop",name+".timer"],capture_output=True,text=True)
     service.unlink(missing_ok=True);timer.unlink(missing_ok=True)
     run(["systemctl","--user","daemon-reload"],capture_output=True)
     return r.returncode==0
    cleanup=remove
    if run(["systemctl","--user","daemon-reload"],capture_output=True).returncode or run(["systemctl","--user","start",name+".timer"],capture_output=True).returncode:raise RuntimeError("User systemd timer could not start")
    registered=True
   else:
    backend="cron"
    if not shutil.which("crontab"):raise RuntimeError("No accessible user systemd instance or crontab executable")
    mark="# "+name
    before=run(["crontab","-l"],capture_output=True,text=True)
    if before.returncode and "no crontab" not in before.stderr.lower():raise RuntimeError("Unable to safely inspect crontab: "+before.stderr)
    prior=before.stdout if before.returncode==0 else ""
    line="* * * * * "+shlex.join(cmd).replace("%","\\%")+" "+mark
    def remove():
     # Re-read current crontab so unrelated changes are preserved.
     r=run(["crontab","-l"],capture_output=True,text=True)
     if r.returncode:return False
     new="\n".join(l for l in r.stdout.splitlines() if not l.endswith(mark))+"\n"
     return run(["crontab","-"],input=new,text=True,capture_output=True).returncode==0
    cleanup=remove
    r=run(["crontab","-"],input=prior.rstrip("\n")+"\n"+line+"\n",text=True,capture_output=True)
    if r.returncode:raise RuntimeError("Could not register cron self-test: "+r.stderr)
    registered=True
  deadline=time.monotonic()+timeout
  while time.monotonic()<deadline:
   if marker.exists():
    try:
     found=json.loads(marker.read_text(encoding="utf-8"))
     if found.get("token")==name:fired=found;break
    except (ValueError,OSError):pass
   time.sleep(1)
  if not fired:raise RuntimeError("Scheduled marker did not appear before timeout; scheduler may be inactive or the computer/agent session may not be running.")
 except (RuntimeError,OSError) as exc:error=str(exc)
 finally:
  if cleanup is not None:
   try:cleaned=bool(cleanup())
   except Exception as exc:error=(error+"; " if error else "")+"Cleanup error: "+str(exc)
  if registered and not cleaned:error=(error+"; " if error else "")+"Temporary job cleanup could not be verified; remove it: "+name
  report={"platform":system,"backend":backend,"registered":registered,"scheduled_trigger_verified":bool(fired),"cleanup_verified":cleaned,"marker":str(marker),"fired":fired,"elapsed_seconds":round(time.monotonic()-started,2),"status":"passed" if fired and cleaned and not error else "failed_or_blocked","error":error}
  atomic_text(state/"scheduler-test.json",json.dumps(report,indent=2));print(json.dumps(report,indent=2))
 return 0 if report["status"]=="passed" else 1
