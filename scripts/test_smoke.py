#!/usr/bin/env python3
"""Offline tests of metadata discovery, runtime detection, promotion, migration and rollback."""
import csv,json,os,sys,tempfile,unittest,subprocess
from pathlib import Path
import discover,manage,runtime,scheduler,bootstrap,install_scope,install_gui,install_menu,export_categories,startup,test_onboarding,audit_packages
from unittest.mock import patch
from subprocess import CompletedProcess
class Smoke(unittest.TestCase):
 def test_seed_sharding_exact_case_sensitive_union(self):
  names=audit_packages.seed_names()
  self.assertNotIn("lipidR",names); self.assertIn("lipidr",names)
  self.assertEqual(len(names),450)
  self.assertEqual(len([p for i in range(8) for p in audit_packages.shard_names(i,8)]),450)
  self.assertEqual(set(p for i in range(8) for p in audit_packages.shard_names(i,8)),set(names))
 def test_excluded_packages_cannot_reenter_install_catalog(self):
  excluded=discover.excluded_packages();self.assertEqual(len(excluded),84)
  self.assertFalse(excluded & set(audit_packages.seed_names()))
  with tempfile.TemporaryDirectory() as t:
   state=Path(t); discover.write_csv(state/"catalog.csv",[dict(package="scClassify",tier="taskview",origin="cran",status="official_index")])
   self.assertNotIn("scClassify",manage.select(state,"all"))
   with self.assertRaises(RuntimeError):manage.select(state,"none",["scClassify"])
   self.assertEqual(len(manage.select(state,"proteomics,single_cell,spatial_omics,bulk_transcriptomics")),127)
 def test_seed_aggregate_rejects_duplicate_and_missing(self):
  with tempfile.TemporaryDirectory() as t, patch.object(audit_packages,"seed_names",return_value=["lipidR","lipidr"]):
   root=Path(t)
   for i,name in enumerate(["lipidR","lipidr"]):
    folder=root/f"seed-audit-{i}"/"seed-audit"; folder.mkdir(parents=True)
    (folder/"audit.csv").write_text(f"package,install,health,status\n{name},installed,healthy,passed\n",encoding="utf-8")
    (folder/"audit.json").write_text(json.dumps({"requested":[name],"shard":i,"shards":2,"counts":{"passed":1},"all_passed":True,"dependency_failures":{},"error":None}),encoding="utf-8")
   self.assertTrue(audit_packages.verify_all(root,2)["all_passed"])
   (root/"seed-audit-1"/"seed-audit"/"audit.csv").write_text("package,install,health,status\nlipidR,installed,healthy,passed\n",encoding="utf-8")
   result=audit_packages.verify_all(root,2)
   self.assertFalse(result["all_passed"]); self.assertEqual(result["duplicate"],["lipidR"]); self.assertEqual(result["missing"],["lipidr"])
 def test_archive_identity_with_crlf_checkout(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t); checkout=root/"checkout"; checkout.mkdir(); archive=root/"archive"; archive.mkdir()
   def git(*args):
    return subprocess.check_output(["git",*args],cwd=checkout,stderr=subprocess.STDOUT)
   git("init","-q"); git("config","core.autocrlf","false")
   for name,data in {"VERSION":b"1.0.0-rc13\n","SKILL.md":b"---\nname: test\n---\n"}.items():
    (checkout/name).write_bytes(data); (archive/name).write_bytes(data)
   git("add","VERSION","SKILL.md")
   git("-c","user.name=Radar Test","-c","user.email=radar@example.invalid","-c","commit.gpgsign=false","commit","-qm","fixture")
   sha=git("rev-parse","HEAD").decode().strip()
   # Simulate Git's Windows checkout newline conversion.
   (checkout/"VERSION").write_bytes(b"1.0.0-rc13\r\n")
   test_onboarding.verify_archive_identity(archive,checkout,sha)
   (archive/"VERSION").write_bytes(b"1.0.0-rc14\n")
   with self.assertRaises(RuntimeError):test_onboarding.verify_archive_identity(archive,checkout,sha)
 def test_catalog(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);f=root/"fixture";f.mkdir();state=root/"state"
   sources={
    "cran":"Package: OlinkAnalyze\nVersion: 5.1.0\n\nPackage: scClassify\nVersion: 1.0.0\n\nPackage: NewOmics\nVersion: 1.0.0\n\nPackage: SupportPkg\nVersion: 1.2\nImports: stats,\n utils\n\nPackage: UnrelatedPkg\nVersion: 1.0\n",
    "bioc_software":"Package: limma\nVersion: 3.64.1\n\nPackage: NewBioc\nVersion: 1.0\n",
    "bioc_annotation":"Package: org.Hs.eg.db\nVersion: 3.21\n",
    "bioc_experiment":"Package: DemoData\nVersion: 1.2\n",
    "omics_taskview":'<a href="https://CRAN.R-project.org/package=NewOmics">NewOmics</a><a href="https://CRAN.R-project.org/package=scClassify">scClassify</a>',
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
   self.assertNotIn("scClassify",rows)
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
  self.assertEqual(len(rows),450)
  self.assertEqual(len({r["package"] for r in rows}),len(rows))
  self.assertTrue(all(discover.PKG_RE.fullmatch(r["package"]) for r in rows))
  selected=manage.select(Path("/nonexistent"),"proteomics")
  for pkg in ("OlinkAnalyze","DEqMS","MSstats"):self.assertIn(pkg,selected)
  self.assertIn("renv",manage.select(Path("/nonexistent"),"starter"))
  self.assertRaises(RuntimeError,manage.select,Path("/nonexistent"),"wrong")
 def test_category_aliases_and_union(self):
  state=Path("/nonexistent")
  a=set(manage.select(state,"single-cell"));b=set(manage.select(state,"variant-calling"))
  self.assertIn("Seurat",a)
  self.assertEqual(a|b,set(manage.select(state,"single-cell,variant-calling")))
  self.assertNotIn("OlinkAnalyze",a)
  self.assertIn("single_cell",manage.category_counts())
  with self.assertRaises(RuntimeError):manage.normalize_profile("fake-category")
 def test_project_skill_only_and_state_isolation(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t).resolve();home=root/"home";home.mkdir();a=root/"project A";a.mkdir();b=root/"project B";b.mkdir()
   (a/".Rprofile").write_text("# existing project config\n")
   with patch.object(Path,"home",return_value=home),patch.object(manage,"DEFAULT",home/install_scope.STATE_NAME),patch.object(runtime,"choose",side_effect=AssertionError("skill-only/dry-run must not invoke R")):
    with patch("builtins.print"):
     self.assertEqual(bootstrap.main(["--project",str(a),"--categories","single-cell","--dry-run"]),0)
     self.assertFalse((a/install_scope.STATE_NAME).exists())
     self.assertEqual(bootstrap.main(["--project",str(a),"--agent","both","--skill-only"]),0)
     self.assertEqual(bootstrap.main(["--project",str(b),"--agent","codex","--skill-only"]),0)
    self.assertFalse((home/install_scope.STATE_NAME).exists())
    self.assertFalse((home/".agents").exists())
    ast=a/install_scope.STATE_NAME;bst=b/install_scope.STATE_NAME
    a_skill=a/".agents/skills/omics-package-radar"
    self.assertTrue((a/".claude/skills/omics-package-radar/SKILL.md").is_file())
    self.assertTrue((a_skill/"SKILL.md").is_file())
    self.assertTrue((ast/".gitignore").is_file())
    self.assertFalse((ast/"current-library.txt").exists())
    manage.activate_file(ast);self.assertIn("include.site=FALSE",(ast/"activate.R").read_text())
    self.assertFalse((ast/"scheduler.json").exists())
    self.assertEqual(install_scope.resolve_state(source=a_skill,cwd=b),ast)
    self.assertEqual(install_scope.resolve_state(source=ast/"runtime",cwd=b),ast)
    self.assertEqual(install_scope.resolve_state(source=manage.ROOT,cwd=b),bst)
    self.assertEqual(install_scope.resolve_state(project=b,source=a_skill,cwd=a),bst)
    self.assertEqual(install_scope.resolve_state(force_global=True,source=a_skill,cwd=a),home/install_scope.STATE_NAME)
    self.assertEqual((a/".Rprofile").read_text(),"# existing project config\n")
    with patch("builtins.print"):
     self.assertEqual(bootstrap.main(["--global","--agent","codex","--skill-only"]),0)
    self.assertTrue((home/".agents/skills/omics-package-radar/SKILL.md").is_file())
    self.assertTrue((home/install_scope.STATE_NAME/"runtime/scripts/manage.py").is_file())
 def test_project_weekly_default_policy(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);state=root/install_scope.STATE_NAME
   state.mkdir();(state/"installation.json").write_text('{"scope":"project"}')
   with patch.object(scheduler,"schedule",return_value={"backend":"mock"}) as call,patch.object(scheduler,"status",return_value={"registered":True}),patch("builtins.print"):
    with patch.object(sys,"argv",["manage.py","--project",str(root),"schedule"]):self.assertEqual(manage.main(),0)
    self.assertIs(call.call_args.args[-1],False)
    with patch.object(sys,"argv",["manage.py","--project",str(root),"schedule","--auto-update"]):self.assertEqual(manage.main(),0)
    self.assertIs(call.call_args.args[-1],True)
 def test_gui_plan_and_category_manifests(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t).resolve();state=root/install_scope.STATE_NAME
   p=install_gui.make_plan("project",str(root),"categories",["single_cell","proteomics"],"both","--discover-only")
   self.assertEqual(p["names"],manage.select(state,"single_cell,proteomics"))
   self.assertIn("--project",p["args"]);self.assertIn("--discover-only",p["args"])
   self.assertFalse(state.exists())
   self.assertEqual(install_gui.make_plan("project",str(root),"skill-only",[],"auto","--auto-update")["names"],[])
   with self.assertRaises(RuntimeError):install_gui.make_plan("project",str(root),"categories",[],"auto","--discover-only")
  for name,content in export_categories.manifests().items():
   self.assertEqual((manage.ROOT/"references/categories"/name).read_text(encoding="utf-8"),content)
 def test_console_picker_preview_and_cancel(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t).resolve()
   with patch("builtins.input",side_effect=["2",str(root),"3","12,15","4","1","2"]),patch("builtins.print"),patch.object(runtime,"choose",side_effect=AssertionError("Selection and preview must not detect R")):
    self.assertEqual(bootstrap.main(["--interactive"]),0)
   self.assertFalse((root/install_scope.STATE_NAME).exists())
   with patch("builtins.input",side_effect=["0"]),patch("builtins.print"):
    self.assertEqual(bootstrap.main(["--interactive"]),0)
 def test_shared_r_startup_registration(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);home=root/"home";home.mkdir();state=root/"state";state.mkdir()
   profile=home/".Rprofile";original=b"# existing R settings\noptions(width=90)\n";profile.write_bytes(original)
   info={"user_home":str(home),"user_profile":""}
   self.assertTrue(startup.register(state,info)["registered"])
   first=profile.read_bytes();self.assertTrue(first.startswith(original));self.assertIn(startup.START,first);self.assertIn(b"renv.lock",first)
   self.assertEqual((state/"r-profile-before-radar.backup").read_bytes(),original)
   self.assertTrue(startup.register(state,info)["registered"])
   self.assertEqual(profile.read_bytes(),first)
   self.assertFalse(startup.register(state,{**info,"user_profile":"custom"})["registered"])
   self.assertEqual(profile.read_bytes(),first)
   profile.write_bytes(original+startup.START)
   self.assertFalse(startup.register(state,info)["registered"])
   self.assertEqual(profile.read_bytes(),original+startup.START)
 def test_r_info_is_read_only_and_host_scoped(self):
  with tempfile.TemporaryDirectory() as t:
   state=Path(t)/"not-created"
   with patch.object(sys,"argv",["manage.py","--state",str(state),"r-info"]),patch.object(runtime,"inventory",return_value=[]),patch.object(runtime,"choose",side_effect=RuntimeError("Rscript not found")),patch("builtins.print") as printer:
    self.assertEqual(manage.main(),1)
    result=json.loads(printer.call_args.args[0])
    self.assertEqual(result["detection_scope"],"current_execution_host_only")
    self.assertIn("not a remote user device",result["selected_error"])
    self.assertFalse(state.exists())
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
 def test_linux_failed_systemd_falls_back_to_cron(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);state=root/"state";home=root/"home";home.mkdir()
   commands=[];cron=[]
   def fake(cmd,**kwargs):
    commands.append(cmd)
    if cmd==["crontab","-l"]:return CompletedProcess(cmd,0,"5 6 * * * echo unrelated\n"+"".join(cron),"")
    if cmd==["crontab","-"]:cron.append(kwargs["input"]);return CompletedProcess(cmd,0,"","")
    if "enable" in cmd:return CompletedProcess(cmd,1,"","failed to start")
    if "is-active" in cmd:return CompletedProcess(cmd,3,"","")
    return CompletedProcess(cmd,0,"","")
   with patch.object(Path,"home",return_value=home),patch.object(scheduler.platform,"system",return_value="Linux"),patch.object(scheduler.shutil,"which",return_value="/mock/command"),patch.object(scheduler,"run",side_effect=fake):
    info=scheduler.schedule(manage.ROOT,state,"Monday",8,True)
    self.assertEqual(info["backend"],"cron")
    self.assertTrue(scheduler.status(state)["registered"])
    self.assertTrue(any("disable" in c and "--now" in c for c in commands))
    self.assertFalse((home/".config/systemd/user"/(info["name"]+".timer")).exists())
    self.assertIn("echo unrelated",cron[-1])
    self.assertEqual(cron[-1].count("# "+info["name"]),1)
    self.assertTrue(any("0 8 * * 1 " in line and "--apply-updates" in line for line in cron[-1].splitlines()))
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
