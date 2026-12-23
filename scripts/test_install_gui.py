"""Actual Tk widget test. Run with a desktop or xvfb-run (not a mock GUI)."""
import tkinter as tk
from tkinter import ttk,filedialog,messagebox
from pathlib import Path
from unittest.mock import patch
from tempfile import TemporaryDirectory
import install_gui,manage,runtime,prerequisites
def main():
 with TemporaryDirectory() as t:
  p=Path(t).resolve()
  root=tk.Tk()
  with patch.object(runtime,"choose",side_effect=AssertionError("Opening installer must not detect R")):
   ui=install_gui.create_window(root,tk,ttk,filedialog,messagebox)
  root.update_idletasks();root.update()
  assert len(ui["categories"])==len(manage.category_counts())
  assert ui["scope"].get()=="global"
  assert not ui["project_entry"].winfo_ismapped()
  assert not ui["browse_button"].winfo_ismapped()
  assert "--global" in ui["plan"]()["args"]
  ui["scope"].set("project");ui["project"].set(str(p));ui["mode"].set("categories")
  ui["categories"]["single_cell"].set(True);ui["categories"]["proteomics"].set(True)
  ui["policy"].set(list(install_gui.POLICIES)[1]);ui["refresh"]();root.update_idletasks()
  assert ui["project_entry"].winfo_ismapped()
  assert ui["browse_button"].winfo_ismapped()
  plan=ui["plan"]()
  assert plan["names"]==manage.select(p/".omics-package-radar","single_cell,proteomics")
  assert plan["names"] and len(plan["names"]) == len(set(plan["names"]))
  assert not (p/".omics-package-radar").exists()
  with patch.object(messagebox,"askyesno",return_value=False):
   ui["install"]();assert ui["chosen"]["args"] is None
  with patch.object(messagebox,"askyesno",return_value=True),patch.object(prerequisites,"inventory",return_value={"R":{"version":"4.6.2"},"RStudio":None}):
   ui["install"]()
  assert "--install-missing" in ui["chosen"]["args"]
  assert "--categories" in ui["chosen"]["args"] and "--discover-only" in ui["chosen"]["args"]
  assert not (p/".omics-package-radar").exists()
  print("Real Tk GUI selection, preview validation and confirmation passed.")
if __name__=="__main__":main()
