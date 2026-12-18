"""Resolve global, project-local and explicitly selected Radar state safely."""
import json
from pathlib import Path
STATE_NAME=".omics-package-radar"
INSTALL_MARKER=".omics-package-radar-installed"
def project_root(path):
 p=Path(path).expanduser().resolve()
 if not p.is_dir():raise RuntimeError("Project directory does not exist: "+str(p))
 if p==Path.home().resolve():raise RuntimeError("Use --global for the home directory; choose a separate project directory.")
 return p
def contained(path,root):
 p=Path(path).resolve();root=Path(root).resolve()
 if not p.is_relative_to(root):raise RuntimeError("Project path escapes its root (possibly a symlink): "+str(path))
 return p
def project_state(path):
 root=project_root(path)
 return contained(root/STATE_NAME,root)
def resolve_state(state=None,project=None,force_global=False,source=None,cwd=None,default=None):
 if state is not None:return Path(state).expanduser().resolve()
 if project is not None:return project_state(project)
 default=Path(default or Path.home()/STATE_NAME).expanduser().resolve()
 if force_global:return default
 source=Path(source).resolve() if source is not None else None
 # An explicitly invoked project-installed skill must never silently use the global library.
 if source:
  marker=source/INSTALL_MARKER
  if marker.is_file():
   try:metadata=json.loads(marker.read_text(encoding="utf-8"))
   except (ValueError,OSError):metadata={}  # legacy global skill marker
   if metadata.get("scope")=="project":
    root=source.parent.parent.parent
    return project_state(root)
 # A project runtime copied by the installer is also bound to that project.
 if source and source.name=="runtime" and source.parent.name==STATE_NAME:
  if (source.parent/"installation.json").is_file():
   try:
    if json.loads((source.parent/"installation.json").read_text(encoding="utf-8")).get("scope")=="project":
     return project_state(source.parent.parent)
   except (ValueError,OSError) as exc:raise RuntimeError("Invalid project installation metadata: "+str(exc))
 # Global skill or repository CLI invoked in an already installed project: choose nearest project.
 here=Path(cwd or Path.cwd()).resolve()
 for root in (here,*here.parents):
  marker=root/STATE_NAME/"installation.json"
  if not marker.is_file():continue
  try:metadata=json.loads(marker.read_text(encoding="utf-8"))
  except (ValueError,OSError) as exc:raise RuntimeError("Invalid project installation metadata: "+str(exc))
  if metadata.get("scope")=="project":return project_state(root)
 # Respect a custom state configured by the globally installed skill.
 if source and (source/INSTALL_MARKER).is_file():
  try:metadata=json.loads((source/INSTALL_MARKER).read_text(encoding="utf-8"))
  except (ValueError,OSError):metadata={}
  if metadata.get("scope")=="global" and metadata.get("state"):
   return Path(metadata["state"]).expanduser().resolve()
 return default
