#!/usr/bin/env python3
"""Offline tests of metadata discovery, runtime detection, promotion, migration and rollback."""
import csv,json,os,sys,tempfile,unittest
from pathlib import Path
import discover,manage,runtime,scheduler
from unittest.mock import patch
from subprocess import CompletedProcess
class Smoke(unittest.TestCase):
 def test_catalog(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);f=root/"fixture";f.mkdir();state=root/"state"
   sources={
    "cran":"Package: OlinkAnalyze\nVersion: 5.1.0\n\nPackage: NewOmics\nVersion: 1.0.0\n\nPackage: SupportPkg\nVersion: 1.2\nImports: stats,\n utils\n\nPackage: UnrelatedPkg\nVersion: 1.0\n",
    "bioc_software":"Package: limma\nVersion: 3.64.1\n\nPackage: NewBioc\nVersion: 1.0\n",
    "bioc_annotation":"Package: org.Hs.eg.db\nVersion: 3.21\n",
    "bioc_experiment":"Package: DemoData\nVersion: 1.2\n",
    "omics_taskview":'<a href="https://CRAN.R-project.org/package=NewOmics">NewOmics</a>',
    "taskview_MachineLearning":'<a href="https://CRAN.R-project.org/package=SupportPkg">SupportPkg</a>',
    "europepmc":json.dumps({"resultList":{"result":[{"id":"123","doi":"10.1234/fixture","title":"NewOmics: A fixture R package"}]}})
   }
   for key in ["omics","proteomics","transcriptomics","metabolomics","single-cell","spatial-transcriptomics","biomarker","multiomics"]:
    sources["github_"+key]=json.dumps({"items":[{"full_name":"fixture/omics","html_url":"https://github.com/fixture/omics","pushed_at":"2026-01-01","stargazers_count":1}]})
   sources["description_fixture_omics"]="Package: FixtureOmics\nVersion: 0.1.0\nTitle: Fixture Omics Package\nLicense: MIT\n"
   for k,v in sources.items():(f/k).write_text(v)
   self.assertEqual(discover.refresh(state,f),0)
   rows={r["package"]:r for r in discover.csv_read(state/"catalog.csv")}
   self.assertEqual(rows["OlinkAnalyze"]["origin"],"cran")
   self.assertEqual(rows["SupportPkg"]["tier"],"related_taskview")
   self.assertNotIn("UnrelatedPkg",rows)
   registry={r["package"]:r for r in discover.csv_read(state/"registry.csv")}
   self.assertEqual(registry["SupportPkg"]["imports"],"stats, utils")
   self.assertIn("UnrelatedPkg",registry)
   self.assertNotIn("SupportPkg",manage.select(state,"all"))
   self.assertEqual(rows["NewOmics"]["tier"],"taskview")
   self.assertEqual(rows["NewBioc"]["status"],"official_index")
   self.assertEqual(rows["FixtureOmics"]["status"],"github_candidate")
   self.assertIn("NewOmics",manage.select(state,"all"))
   self.assertNotIn("FixtureOmics",manage.select(state,"all"))
   self.assertNotIn("NewBioc",manage.select(state,"all"))
   self.assertEqual(len(json.loads((state/"research-leads.json").read_text())),2)
   (f/"cran").unlink()
   self.assertEqual(discover.refresh(state,f,skip_leads=True),2)
   rows={r["package"]:r for r in discover.csv_read(state/"catalog.csv")}
   self.assertEqual(rows["OlinkAnalyze"]["status"],"stale_index")
   self.assertEqual(rows["FixtureOmics"]["status"],"github_candidate")
 def test_catalog_seed(self):
  rows=manage.seed_rows()
  self.assertEqual(len(rows),534)
  self.assertEqual(len({r["package"] for r in rows}),len(rows))
  self.assertTrue(all(discover.PKG_RE.fullmatch(r["package"]) for r in rows))
  selected=manage.select(Path("/nonexistent"),"proteomics")
  for pkg in ("OlinkAnalyze","DEqMS","MSstats"):self.assertIn(pkg,selected)
  self.assertIn("renv",manage.select(Path("/nonexistent"),"starter"))
  self.assertRaises(RuntimeError,manage.select,Path("/nonexistent"),"wrong")
 def test_release(self):
  self.assertEqual(runtime.latest_release('<a href="R-4.9.9.tar.gz">old</a> <a href="R-4.10.0.tar.gz">latest</a>'),"4.10.0")
  self.assertEqual(runtime.minor("4.10.1"),"4.10")
  with self.assertRaises(RuntimeError):runtime.latest_release("No version")
 def test_registration_copy(self):
  with tempfile.TemporaryDirectory() as t:
   state=Path(t);path=scheduler.copy_runtime(manage.ROOT,state)
   self.assertTrue((path/"scripts/manage.py").exists())
   self.assertEqual(scheduler.copy_runtime(path,state),path)
   self.assertFalse(scheduler.status(state)["registered"])
 def test_windows_scheduler_configuration(self):
  with tempfile.TemporaryDirectory() as t:
   state=Path(t)/"state"
   with patch.object(scheduler.platform,"system",return_value="Windows"),patch.object(scheduler,"run",return_value=CompletedProcess([],0,"Ready","")) as run:
    d=scheduler.schedule(manage.ROOT,state,"Monday",8,True)
    self.assertEqual(d["backend"],"windows-task")
    self.assertIn("Register-ScheduledTask",run.call_args_list[0].args[0][-1])
    self.assertIn("--apply-updates",d["command"])
    self.assertTrue(scheduler.status(state)["registered"])
 def test_linux_cron_preserves_existing_entries(self):
  with tempfile.TemporaryDirectory() as t:
   state=Path(t)/"state"
   calls=[]
   def fake(cmd,**kwargs):
    calls.append((cmd,kwargs))
    if cmd==["crontab","-l"]:return CompletedProcess(cmd,0,"5 6 * * * echo unrelated\n","")
    return CompletedProcess(cmd,0,"","")
   with patch.object(scheduler.platform,"system",return_value="Linux"),patch.object(scheduler.shutil,"which",side_effect=lambda n:None if n=="systemctl" else "/mock/crontab"),patch.object(scheduler,"run",side_effect=fake):
    d=scheduler.schedule(manage.ROOT,state,"Monday",8,False)
    self.assertEqual(d["backend"],"cron")
    write=next(kw["input"] for cmd,kw in calls if cmd==["crontab","-"])
    self.assertIn("5 6 * * * echo unrelated",write);self.assertIn("0 8 * * 1",write)
    self.assertNotIn("--apply-updates",write)
 @unittest.skipIf(not hasattr(os,"getuid"),"macOS launchd uses POSIX UID")
 def test_macos_launch_agent_configuration(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);state=root/"state"
   with patch.object(scheduler.platform,"system",return_value="Darwin"),patch.object(scheduler.Path,"home",return_value=root),patch.object(scheduler,"run",return_value=CompletedProcess([],0,"","")):
    d=scheduler.schedule(manage.ROOT,state,"Monday",8,True)
    self.assertEqual(d["backend"],"launchd")
    import plistlib
    with (root/"Library/LaunchAgents"/(d["name"]+".plist")).open("rb") as f: spec=plistlib.load(f)
    self.assertEqual(spec["StartCalendarInterval"],{"Weekday":1,"Hour":8,"Minute":0})
 @unittest.skipIf(os.name=="nt","mock executable uses POSIX shebang; real R CI is separate")
 def test_stage_rollback_migration(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);state=root/"state";r1=root/"Rscript45";r2=root/"Rscript46"
   def mock(path,version):
    template='''import csv,sys,pathlib
if '-e' in sys.argv:
 print('version\\tVERSION')
 print('r_home\\t/mock/R')
 print('platform\\tmock')
 print('system_library\\t/mock/R/library')
 print('library_paths\\t/mock/R/library')
 sys.exit(0)
mode,lib,req,report=sys.argv[-4:]
lib=pathlib.Path(lib);report=pathlib.Path(report);state=lib/'mock_packages.txt'
pkgs=state.read_text().splitlines() if state.exists() else []
requested=pathlib.Path(req).read_text().split()
if mode=='install':
 pkgs=sorted(set(pkgs+[p for p in requested if p!='FailPkg']));state.write_text('\\n'.join(pkgs))
if mode=='update':requested=sorted(set(requested+pkgs))
if mode=='check':requested=sorted(set(requested+pkgs))
with report.open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['package','previous_version','available_version','installed_version','status'])
 for p in requested:w.writerow([p,'1.0','1.0','1.0','healthy' if p in pkgs else 'failed'])
with pathlib.Path(str(report)+'.snapshot.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['package','version'])
 for p in pkgs:w.writerow([p,'1.0'])
'''
    path.write_text("#!"+sys.executable+"\n"+template.replace("VERSION",version));path.chmod(0o755)
   mock(r1,"4.5.1");mock(r2,"4.6.1")
   info1=runtime.probe(r1);info2=runtime.probe(r2)
   self.assertEqual(info1["minor"],"4.5")
   self.assertEqual(manage.action(state,"install",info1,"none",["OlinkAnalyze"]),0)
   first=manage.active(state);self.assertEqual(manage.action(state,"check",info1),0)
   self.assertTrue((first/".omics-package-radar-manifest.csv").exists())
   with self.assertRaises(RuntimeError):manage.action(state,"install",info1,"none",["FailPkg"])
   self.assertEqual(manage.active(state),first)
   self.assertEqual(manage.action(state,"update",info1),0)
   self.assertNotEqual(manage.active(state),first)
   self.assertEqual(manage.rollback(state,info1),0);self.assertEqual(manage.active(state),first)
   with self.assertRaises(RuntimeError):manage.action(state,"update",info2)
   self.assertEqual(manage.action(state,"migrate",info2),0)
   self.assertEqual(manage.active(state).parent.name,"R-4.6")
   self.assertTrue(first.exists())
if __name__=="__main__":unittest.main()
