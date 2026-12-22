"""Portable, opt-in text-menu installer. No writes or network until confirmation."""
from pathlib import Path
import manage,install_scope,runtime
LABELS={
 "biomarker_ml":"Biomarkers & machine learning / 生物标志物与机器学习",
 "bulk_transcriptomics":"Bulk transcriptomics / 转录组",
 "clinical_statistics":"Clinical statistics / 临床统计",
 "data_io":"Data input/output / 数据导入导出",
 "environment":"R environment / R 环境",
 "genomics_variants":"Genomics & variant calling / 基因组与变异",
 "metabolomics_lipidomics":"Metabolomics & lipidomics / 代谢组与脂质组",
 "microbiome":"Microbiome / 微生物组",
 "multiomics":"Multi-omics integration / 多组学整合",
 "omics_infrastructure":"Omics infrastructure / 组学数据基础工具",
 "pathways_networks":"Pathways & networks / 通路与网络",
 "proteomics":"Proteomics & Olink / 蛋白组与 Olink",
 "quality_control":"Quality control / 质量控制",
 "reproducibility":"Reproducibility / 可重复性",
 "single_cell":"Single-cell / 单细胞",
 "spatial_omics":"Spatial omics / 空间组学",
 "visualization":"Visualization / 科研可视化",
}
class Cancelled(Exception):pass
def choose(prompt,options,default=None):
 while True:
  print("\n"+prompt)
  for i,item in enumerate(options,1):print(f"  {i}. {item}")
  print("  0. Cancel / 取消")
  raw=input(f"Choice / 选择 [{default}]: " if default is not None else "Choice / 选择: ").strip()
  if not raw and default is not None:raw=str(default)
  if raw=="0":raise Cancelled()
  if raw.isdigit() and 1<=int(raw)<=len(options):return int(raw)
  print("Please enter a listed number / 请输入有效编号。")
def ask_categories():
 counts=manage.category_counts();keys=list(counts)
 while True:
  print("\nChoose one or more domains / 选择一个或多个研究方向")
  for i,key in enumerate(keys,1):print(f"  {i:2}. {LABELS.get(key,key)} ({counts[key]} seeds)")
  print("   0. Cancel / 取消")
  value=input("Numbers separated by commas / 编号用逗号分隔: ").strip()
  if value=="0":raise Cancelled()
  parts=[p.strip() for p in value.replace("，",",").split(",")]
  if all(p.isdigit() and 1<=int(p)<=len(keys) for p in parts):
   return ",".join(dict.fromkeys(keys[int(p)-1] for p in parts))
  print("Invalid selection. Example: 1,3,5 / 例如：1,3,5")
def ask_project():
 while True:
  raw=input("Existing project folder / 已存在的项目文件夹 (0 = cancel): ").strip()
  if raw=="0":raise Cancelled()
  if raw[:1] in {'"',"'"} and raw[-1:]==raw[:1]:raw=raw[1:-1]
  if not raw:print("Enter a folder path / 请输入文件夹路径。");continue
  try:return install_scope.project_root(Path(raw))
  except RuntimeError as err:print(str(err))
def collect():
 try:
  print("\n=== Omics Package Radar | Installation Wizard / 安装向导 ===")
  print("Nothing is installed until you confirm / 确认之前不会安装或修改文件。")
  try:
   detected=runtime.choose(manage.DEFAULT)
   print(f"Detected local R / 已检测本地 R: {detected['version']} | {detected['rscript']}")
  except RuntimeError:
   print("R not detected / 未检测到 R，安装时会提示配置。")
  scope=choose("1. Installation scope / 安装范围",["Local R - shared (default) / 本机 R（默认）","Project - isolated per project / 按项目隔离"],1)
  project=ask_project() if scope==2 else None
  state=install_scope.project_state(project) if project is not None else manage.DEFAULT
  args=["--project",str(project)] if project is not None else ["--global"]
  starter=len(manage.select(state,"starter"));core=len(manage.select(state,"core"))
  mode=choose("2. Package selection / 软件包选择",[
   f"Starter / 入门 ({starter} seed packages)",
   f"Core / 核心科研包 ({core} seed packages)",
   "Choose research categories / 按科研分类选择",
   "All curated candidates + Omics Task View / 完整候选清单（耗时较长）",
   "Skill only / 仅 Skill，不安装 R 或软件包"],1)
  profile={1:"starter",2:"core",4:"all",5:"starter"}.get(mode)
  if mode==3:
   profile=ask_categories()
   args+=["--categories",profile]
  elif mode==5:args.append("--skill-only")
  else:args+=["--profile",profile]
  agent=choose("3. AI assistant / AI 助手",["Auto detect / 自动识别","Codex","Claude Code","Both / 两者","CLI only / 仅命令行"],1)
  args+=["--agent",["auto","codex","claude","both","none"][agent-1]]
  schedule="No new schedule / 不创建定时任务"
  if mode!=5:
   if project is not None:
    opts=["Weekly catalog discovery only (recommended for research reproducibility) / 每周仅更新目录","Weekly discovery + update installed managed packages / 每周更新目录与已安装包","No schedule / 不设定时任务"]
    policies=["--discover-only","--auto-update","--no-schedule"]
   else:
    opts=["Weekly discovery + update installed managed packages / 每周更新目录与已安装包","Weekly catalog discovery only / 每周仅更新目录","No schedule / 不设定时任务"]
    policies=["--auto-update","--discover-only","--no-schedule"]
   policy=choose("4. Weekly maintenance / 每周维护",opts,1);args.append(policies[policy-1]);schedule=opts[policy-1]
  count=0 if mode==5 else len(manage.select(state,profile))
  print("\n--- Installation plan / 安装计划 ---")
  print("Scope / 范围:", "project / 项目" if project is not None else "global / 全局")
  print("Location / 安装位置:",state)
  print("Package selection / 软件包选择:", "skill only / 仅 Skill" if mode==5 else profile)
  print("Selected candidates / 当前候选包数:",count)
  if mode!=5 and project is None:print("Register validated shared library in R user startup; keep existing profile and backup. / 自动注册共享包库，保留原配置及备份。")
  if mode!=5:print("Dependencies and refreshed catalog can change the final count. / 依赖及实时目录可能改变最终数量。")
  if mode==4:print("The all profile may take many hours and substantial disk space. / 完整安装可能耗时数小时且占用大量空间。")
  print("Weekly maintenance / 定时维护:",schedule)
  confirm=choose("Continue? / 确认执行？",["Install now / 立即安装","Dry run only (no changes) / 仅预览，不修改"],None)
  if confirm==2:args.append("--dry-run")
  return args
 except (Cancelled,EOFError,KeyboardInterrupt):
  print("\nCancelled before installation / 已取消，未安装或修改文件。")
  return None
