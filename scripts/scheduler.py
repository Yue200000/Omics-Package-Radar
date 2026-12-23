"""User-scoped, persistent weekly scheduling. No OS-level R upgrades in unattended jobs."""
import hashlib,os,platform,plistlib,shlex,shutil,subprocess,sys
from pathlib import Path
DAYS=["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]
def label(state):return "omics-package-radar-"+hashlib.sha256(str(state.resolve()).encode()).hexdigest()[:10]
def run(cmd,**kw):return subprocess.run([str(x) for x in cmd],check=False,**kw)
def copy_runtime(source,state):
 target=state/"runtime";target.mkdir(parents=True,exist_ok=True)
 source=Path(source).resolve()
 if source!=target.resolve():
  for folder in ("scripts","references","agents"):
   if (source/folder).is_dir():shutil.copytree(source/folder,target/folder,dirs_exist_ok=True,ignore=shutil.ignore_patterns("__pycache__","*.pyc"))
  for name in ("SKILL.md","README.md","LICENSE","VERSION","TROUBLESHOOTING.md","Check-R.R","install.cmd","install.ps1","install.sh"):
   if (source/name).is_file():shutil.copy2(source/name,target/name)
 return target
def command(source,state,apply):
 target=copy_runtime(source,state)
 cmd=[sys.executable,str(target/"scripts/manage.py"),"--state",str(state.resolve()),"weekly"]
 if apply:cmd.append("--apply-updates")
 return cmd
def schedule(source,state,day="Monday",hour=8,apply=True):
 if day not in DAYS or not 0<=hour<=23:raise RuntimeError("Invalid schedule")
 state=state.resolve();state.mkdir(parents=True,exist_ok=True)
 cmd=command(source,state,apply);name=label(state);log=state/"weekly.log";system=platform.system()
 if system=="Windows":
  def ps(s):return "'"+str(s).replace("'","''")+"'"
  argline=subprocess.list2cmdline(cmd[1:])
  code=f"$ErrorActionPreference='Stop'; $a=New-ScheduledTaskAction -Execute {ps(cmd[0])} -Argument {ps(argline)} -WorkingDirectory {ps(state)}; $t=New-ScheduledTaskTrigger -Weekly -DaysOfWeek {day} -At '{hour:02d}:00'; $s=New-ScheduledTaskSettingsSet -StartWhenAvailable -MultipleInstances IgnoreNew; Register-ScheduledTask -TaskName {ps(name)} -Action $a -Trigger $t -Settings $s -Description 'Omics Package Radar weekly catalog and managed package maintenance' -Force"
  r=run(["powershell.exe","-NoProfile","-NonInteractive","-Command",code])
  if r.returncode:raise RuntimeError("Windows task registration failed (policy/permission); use an approved administrator or manually schedule the weekly command.")
  backend="windows-task"
 elif system=="Darwin":
  folder=Path.home()/"Library/LaunchAgents";folder.mkdir(parents=True,exist_ok=True);plist=folder/(name+".plist")
  data={"Label":name,"ProgramArguments":cmd,"StartCalendarInterval":{"Weekday":(DAYS.index(day)+1)%7,"Hour":hour,"Minute":0},"StandardOutPath":str(log),"StandardErrorPath":str(log),"WorkingDirectory":str(state)}
  with plist.open("wb") as f:plistlib.dump(data,f)
  domain=f"gui/{os.getuid()}"
  run(["launchctl","bootout",domain,str(plist)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
  r=run(["launchctl","bootstrap",domain,str(plist)])
  if r.returncode:raise RuntimeError("macOS LaunchAgent registration failed; run in your logged-in user session.")
  backend="launchd"
 else:
  # User systemd timer on supported Linux systems, otherwise cron.
  # A reachable user bus does not guarantee a working timer (e.g. restricted/headless sessions).
  # Keep a previously registered cron backend instead of creating a second native job.
  existing=status(state)
  systemd=existing.get("backend")!="cron" and shutil.which("systemctl") and run(["systemctl","--user","show-environment"],capture_output=True).returncode==0
  backend=None
  if systemd:
   folder=Path.home()/".config/systemd/user";folder.mkdir(parents=True,exist_ok=True)
   def unitarg(s):return '"'+str(s).replace("\\","\\\\").replace('"','\\"').replace("%","%%")+'"'
   (folder/(name+".service")).write_text("[Unit]\nDescription=Omics Package Radar weekly maintenance\n[Service]\nType=oneshot\nExecStart="+" ".join(unitarg(x) for x in cmd)+"\nWorkingDirectory="+unitarg(state)+"\n",encoding="utf-8")
   (folder/(name+".timer")).write_text(f"[Unit]\nDescription=Omics Package Radar weekly maintenance\n[Timer]\nOnCalendar={day[:3]} *-*-* {hour:02d}:00:00\nPersistent=true\n[Install]\nWantedBy=timers.target\n",encoding="utf-8")
   reloaded=run(["systemctl","--user","daemon-reload"]).returncode==0
   enabled=reloaded and run(["systemctl","--user","enable","--now",name+".timer"]).returncode==0
   active=enabled and run(["systemctl","--user","is-active","--quiet",name+".timer"]).returncode==0
   if active:
    backend="systemd-user"
   else:
    # Disable the attempted owned timer before falling back; never leave duplicate weekly jobs.
    print("User systemd timer could not start; attempting verified cron fallback.",file=sys.stderr)
    stopped=run(["systemctl","--user","disable","--now",name+".timer"],capture_output=True)
    still_active=run(["systemctl","--user","is-active","--quiet",name+".timer"]).returncode==0
    if stopped.returncode or still_active:
     raise RuntimeError("User systemd timer could not be safely disabled; repair it before registering cron.")
    for suffix in (".service",".timer"):(folder/(name+suffix)).unlink(missing_ok=True)
    if run(["systemctl","--user","daemon-reload"]).returncode:raise RuntimeError("Could not reload user systemd after cleanup; no cron job registered.")
  if backend is None:
   if not shutil.which("crontab"):raise RuntimeError("Neither user systemd nor cron available. Schedule weekly manually; do not claim auto-update active.")
   mark="# "+name;prior=run(["crontab","-l"],capture_output=True,text=True)
   if prior.returncode and "no crontab" not in prior.stderr.lower():raise RuntimeError("Cannot safely read existing crontab.")
   existing=prior.stdout if prior.returncode==0 else ""
   dow=(DAYS.index(day)+1)%7
   line=f"0 {hour} * * {dow} "+shlex.join(cmd).replace("%","\\%")+" >> "+shlex.quote(str(log)).replace("%","\\%")+" 2>&1 "+mark
   new="\n".join([l for l in existing.splitlines() if not l.endswith(mark)]+[line])+"\n"
   if run(["crontab","-"],input=new,text=True).returncode:raise RuntimeError("Could not register cron job")
   backend="cron"
 info={"backend":backend,"name":name,"day":day,"hour":hour,"apply_package_updates":apply,"command":cmd}
 from discover import atomic_text
 import json
 atomic_text(state/"scheduler.json",json.dumps(info,indent=2));return info
def status(state):
 import json
 p=state/"scheduler.json"
 if not p.exists():return {"registered":False}
 d=json.loads(p.read_text(encoding="utf-8"));name=d["name"];backend=d["backend"]
 cmd=d.get("command",[]);d["runner_available"]=len(cmd)>=2 and Path(cmd[0]).is_file() and Path(cmd[1]).is_file()
 try:
  if backend=="windows-task":
   q=run(["powershell.exe","-NoProfile","-Command",f"Get-ScheduledTask -TaskName '{name}' | Select-Object -ExpandProperty State"],capture_output=True,text=True)
   d["registered"]=q.returncode==0 and bool(q.stdout.strip()) and q.stdout.strip().lower()!="disabled"
  elif backend=="launchd":
   q=run(["launchctl","print",f"gui/{os.getuid()}/{name}"],capture_output=True,text=True);d["registered"]=q.returncode==0
  elif backend=="systemd-user":
   q=run(["systemctl","--user","is-enabled",name+".timer"],capture_output=True,text=True);a=run(["systemctl","--user","is-active","--quiet",name+".timer"],capture_output=True);d["registered"]=q.returncode==0 and a.returncode==0
  elif backend=="cron":
   q=run(["crontab","-l"],capture_output=True,text=True);d["registered"]=q.returncode==0 and "# "+name in q.stdout
  else:d["registered"]=False
 except OSError:d["registered"]=False
 return d
def unschedule(state):
 d=status(state)
 if "backend" not in d:return False
 name=d["name"];backend=d["backend"]
 if backend=="windows-task":q=run(["powershell.exe","-NoProfile","-Command",f"Unregister-ScheduledTask -TaskName '{name}' -Confirm:$false"])
 elif backend=="launchd":
  q=run(["launchctl","bootout",f"gui/{os.getuid()}/{name}"])
  if q.returncode==0:(Path.home()/"Library/LaunchAgents"/(name+".plist")).unlink(missing_ok=True)
 elif backend=="systemd-user":
  q=run(["systemctl","--user","disable","--now",name+".timer"])
  if q.returncode==0:
   for suffix in (".service",".timer"):(Path.home()/".config/systemd/user"/(name+suffix)).unlink(missing_ok=True)
   run(["systemctl","--user","daemon-reload"])
 elif backend=="cron":
  prior=run(["crontab","-l"],capture_output=True,text=True)
  if prior.returncode:raise RuntimeError("Cannot safely inspect cron")
  q=run(["crontab","-"],input="\n".join(l for l in prior.stdout.splitlines() if not l.endswith("# "+name))+"\n",text=True)
 else:raise RuntimeError("Unknown scheduler backend")
 if q.returncode:raise RuntimeError("Could not remove scheduled job")
 (state/"scheduler.json").unlink(missing_ok=True);return True
