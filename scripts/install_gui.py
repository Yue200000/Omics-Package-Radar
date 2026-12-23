"""Desktop category picker; tkinter is optional and the console menu is the fallback."""
from pathlib import Path
import manage, install_scope
from install_menu import LABELS
class GUIUnavailable(RuntimeError):pass
AGENTS={"Auto / 自动":"auto","Codex":"codex","Claude Code":"claude","Both / 两者":"both","CLI only / 仅命令行":"none"}
POLICIES={"Weekly package updates / 每周更新已安装包":"--auto-update","Weekly catalog refresh / 每周仅更新目录":"--discover-only","No schedule / 不创建定时任务":"--no-schedule"}

def make_plan(scope,project,mode,categories,agent,policy):
 if scope not in {"global","project"}:raise RuntimeError("Unknown scope.")
 if scope=="project":
  if not str(project).strip():raise RuntimeError("Choose an existing project folder / 请选择项目文件夹。")
  root=install_scope.project_root(project);state=install_scope.project_state(root)
  args=["--project",str(root)]
 else:state=manage.DEFAULT;args=["--global"]
 if agent not in AGENTS.values():raise RuntimeError("Unknown AI assistant.")
 args+=["--agent",agent]
 if mode=="skill-only":
  args.append("--skill-only");names=[];policy="--no-schedule"
 elif mode=="categories":
  if not categories:raise RuntimeError("Select at least one category / 至少勾选一个分类。")
  profile=manage.normalize_profile(",".join(categories));names=manage.select(state,profile)
  args+=["--categories",profile]
 elif mode in {"starter","core","all"}:
  names=manage.select(state,mode);args+=["--profile",mode]
 else:raise RuntimeError("Unknown installation mode.")
 if mode!="skill-only":
  if policy not in POLICIES.values():raise RuntimeError("Unknown weekly maintenance policy.")
  args.append(policy)
 return {"args":args,"state":str(state),"names":names,"mode":mode,"scope":scope,"policy":policy}

def create_window(root,tk,ttk,filedialog,messagebox):
 root.title("Omics Package Radar | Installation / 安装")
 root.minsize(630,460)
 width=min(900,max(630,root.winfo_screenwidth()-80))
 height=min(720,max(460,root.winfo_screenheight()-100))
 root.geometry(f"{width}x{height}")
 chosen={"args":None}
 scope=tk.StringVar(root,"global");project=tk.StringVar(root,"");mode=tk.StringVar(root,"starter")
 agent=tk.StringVar(root,next(iter(AGENTS)));policy=tk.StringVar(root,next(iter(POLICIES)))
 counts=manage.category_counts();categories={k:tk.BooleanVar(root,False) for k in counts}
 summary=tk.StringVar(root,"");scrollbar=ttk.Scrollbar(root,orient="vertical")
 canvas=tk.Canvas(root,highlightthickness=0,yscrollcommand=scrollbar.set)
 scrollbar.config(command=canvas.yview)
 footer=ttk.Frame(root,padding=(14,8));footer.pack(side="bottom",fill="x")
 scrollbar.pack(side="right",fill="y");canvas.pack(side="left",expand=True,fill="both")
 body=ttk.Frame(canvas,padding=(16,14))
 window=canvas.create_window(0,0,window=body,anchor="nw")
 body.bind("<Configure>",lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
 canvas.bind("<Configure>",lambda e:canvas.itemconfigure(window,width=e.width))
 def wheel(e):
  n=1 if getattr(e,"num",0)==5 else -1 if getattr(e,"num",0)==4 else -int(e.delta/120) if abs(e.delta)>=120 else -int(e.delta)
  if n:canvas.yview_scroll(n,"units")
 root.bind_all("<MouseWheel>",wheel);root.bind_all("<Button-4>",wheel);root.bind_all("<Button-5>",wheel)
 ttk.Label(body,text="Omics Package Radar",font=("TkDefaultFont",17,"bold")).pack(anchor="w")
 ttk.Label(body,text="Select the environment and research categories to install / 选择安装范围与科研分类").pack(anchor="w",pady=(2,10))
 scope_box=ttk.LabelFrame(body,text="Installation scope / 安装范围",padding=8);scope_box.pack(fill="x",pady=(0,8))
 def change_scope():
  policy.set(list(POLICIES)[1 if scope.get()=="project" else 0]);refresh()
 ttk.Radiobutton(scope_box,text="Local R — shared (default) / 本机 R（默认）",value="global",variable=scope,command=change_scope).grid(row=0,column=0,sticky="w")
 ttk.Radiobutton(scope_box,text="Project / 项目隔离",value="project",variable=scope,command=change_scope).grid(row=0,column=1,sticky="w")
 entry=ttk.Entry(scope_box,textvariable=project);entry.grid(row=1,column=0,columnspan=2,sticky="ew",pady=(5,0))
 def browse():
  path=filedialog.askdirectory(parent=root,mustexist=True)
  if path:scope.set("project");project.set(path);change_scope()
 browse_button=ttk.Button(scope_box,text="Browse… / 浏览",command=browse);browse_button.grid(row=1,column=2,padx=(6,0),pady=(5,0))
 scope_box.columnconfigure(1,weight=1)
 pkg_box=ttk.LabelFrame(body,text="Package selection / 软件包选择",padding=8);pkg_box.pack(fill="x",pady=(0,8))
 profiles=[("starter",f"Starter / 入门 ({len(manage.select(manage.DEFAULT,'starter'))})"),("core",f"Core / 核心 ({len(manage.select(manage.DEFAULT,'core'))})"),("categories","Selected categories / 自选分类"),("all","All candidates / 完整候选"),("skill-only","Skill only / 仅 Skill")]
 for i,(value,label) in enumerate(profiles):ttk.Radiobutton(pkg_box,text=label,variable=mode,value=value,command=lambda:refresh()).grid(row=i//3,column=i%3,sticky="w",padx=(0,10),pady=2)
 cat_box=ttk.LabelFrame(body,text="Research categories / 科研分类（可多选）",padding=8);cat_box.pack(fill="x",pady=(0,8))
 tools=ttk.Frame(cat_box);tools.pack(fill="x",pady=(0,3))
 def set_all(value):
  for v in categories.values():v.set(value)
  mode.set("categories");refresh()
 ttk.Button(tools,text="Select all / 全选",command=lambda:set_all(True)).pack(side="left")
 ttk.Button(tools,text="Clear / 清空",command=lambda:set_all(False)).pack(side="left",padx=5)
 grid=ttk.Frame(cat_box);grid.pack(fill="x")
 grid.columnconfigure(0,weight=1);grid.columnconfigure(1,weight=1)
 def select_category():mode.set("categories");refresh()
 columns=2 if width>=800 else 1
 for i,(key,var) in enumerate(categories.items()):
  ttk.Checkbutton(grid,text=f"{LABELS.get(key,key)} ({counts[key]})",variable=var,command=select_category).grid(row=i//columns,column=i%columns,sticky="w",pady=2)
 opt=ttk.LabelFrame(body,text="Assistant & maintenance / AI 助手与定时维护",padding=8);opt.pack(fill="x")
 ttk.Label(opt,text="AI assistant / AI 助手").grid(row=0,column=0,sticky="w")
 ttk.Combobox(opt,textvariable=agent,values=list(AGENTS),state="readonly",width=24).grid(row=0,column=1,sticky="ew",padx=5,pady=2)
 ttk.Label(opt,text="Weekly maintenance / 每周维护").grid(row=1,column=0,sticky="w")
 schedule_box=ttk.Combobox(opt,textvariable=policy,values=list(POLICIES),state="readonly",width=36);schedule_box.grid(row=1,column=1,sticky="ew",padx=5,pady=2)
 opt.columnconfigure(1,weight=1)
 def plan():return make_plan(scope.get(),project.get(),mode.get(),[k for k,v in categories.items() if v.get()],AGENTS[agent.get()],POLICIES[policy.get()])
 def plan_text(p):
  text=f"Location / 安装位置: {p['state']}\nSelected candidates / 候选包: {len(p['names'])}\n"
  text+="Scope / 范围: "+p["scope"]+"\n"
  if p["mode"]!="skill-only":text+="R: Auto-detect when installation starts / 开始安装后自动检测 R。\n"
  text+="Mode / 模式: "+p["mode"]+"\n"
  text+="Maintenance / 定时维护: "+("No schedule / 不创建定时任务" if p["mode"]=="skill-only" else policy.get())
  if p["mode"]!="skill-only" and p["scope"]=="global":text+="\nR startup / R 启动配置：Register validated shared library in user R profile; keep existing settings and backup. / 自动注册共享包库，保留原配置及备份。"
  if p["mode"]!="skill-only":text+="\nDependencies and refreshed indexes may change the final installation count / 实际安装数量含依赖并取决于最新目录。"
  if p["mode"]=="all":text+="\nFull installation may take many hours and substantial disk space / 完整安装可能耗时数小时并占用大量空间。"
  if set(p["names"]) & {"iClusterPlus","velociraptor"}:
   text+="\nWindows: install the matching Rtools first for source builds. / 部分包需从源码安装，请准备与 R 版本匹配的 Rtools。"
  if set(p["names"]) & {"FSelector","rJava","RWeka"}:
   text+="\nJava packages require a matching JDK. / 此选择包含 Java 依赖，请安装匹配的 JDK。"
  return text
 def refresh(*_):
  if scope.get()=="project":
   entry.grid();browse_button.grid()
  else:
   entry.grid_remove();browse_button.grid_remove()
  schedule_box.configure(state="disabled" if mode.get()=="skill-only" else "readonly")
  try:
   p=plan();summary.set(f"{len(p['names'])} candidates / 候选包   |   {p['scope']}   |   {p['state']}")
   install_button.state(["!disabled"]);preview_button.state(["!disabled"])
  except (RuntimeError,ValueError) as err:
   summary.set(str(err));install_button.state(["disabled"]);preview_button.state(["disabled"])
 def preview():
  try:messagebox.showinfo("Installation plan / 安装预览",plan_text(plan()),parent=root)
  except (RuntimeError,ValueError) as err:messagebox.showerror("Check selection / 检查选择",str(err),parent=root)
 def install():
  try:
   p=plan()
   if messagebox.askyesno("Confirm installation / 确认安装",plan_text(p)+"\n\nInstall now? / 确认开始安装？",parent=root):
    if p["mode"]!="skill-only":
     import prerequisites
     tools=prerequisites.inventory(Path(p["state"]))
     missing=[name for name in ("R","RStudio") if not tools[name]]
     if missing:
      prompt="Missing / 缺少 "+", ".join(missing)+"\nInstall now with your system package manager? / 现在使用系统软件管理器安装吗？"
      if messagebox.askyesno("Setup / 环境检测",prompt,parent=root):p["args"].append("--install-missing")
      elif "R" in missing:
       messagebox.showinfo("R required / 需要 R","Install R before continuing. / 请先安装 R。",parent=root)
       return
      else:p["args"].append("--no-rstudio")
    chosen["args"]=p["args"];root.destroy()
  except (RuntimeError,ValueError) as err:messagebox.showerror("Check selection / 检查选择",str(err),parent=root)
 ttk.Label(footer,textvariable=summary,wraplength=max(400,width-55)).pack(anchor="w",fill="x",pady=(0,6))
 buttons=ttk.Frame(footer);buttons.pack(fill="x")
 ttk.Button(buttons,text="Cancel / 取消",command=root.destroy).pack(side="left")
 preview_button=ttk.Button(buttons,text="Preview / 预览",command=preview);preview_button.pack(side="right",padx=5)
 install_button=ttk.Button(buttons,text="Install / 开始安装",command=install);install_button.pack(side="right")
 project.trace_add("write",refresh);agent.trace_add("write",refresh);policy.trace_add("write",refresh)
 refresh()
 return {"chosen":chosen,"plan":plan,"scope":scope,"project":project,"mode":mode,"categories":categories,"agent":agent,"policy":policy,"refresh":refresh,"install":install,"summary":summary,"project_entry":entry,"browse_button":browse_button}

def collect():
 try:
  import tkinter as tk
  from tkinter import ttk,filedialog,messagebox
  root=tk.Tk()
 except (ImportError,RuntimeError) as exc:raise GUIUnavailable(str(exc)) from exc
 except Exception as exc:
  # No display (e.g. SSH/CI) or missing Tk libraries: use the portable menu.
  if type(exc).__name__=="TclError":raise GUIUnavailable(str(exc)) from exc
  raise
 ui=create_window(root,tk,ttk,filedialog,messagebox)
 root.mainloop()
 if ui["chosen"]["args"] is None:print("Cancelled before installation / 已取消，未安装或修改文件。")
 return ui["chosen"]["args"]
