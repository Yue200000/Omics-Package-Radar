"""Run without administrator rights or system installs."""
import unittest
from unittest.mock import patch, Mock
from pathlib import Path
import prerequisites as pre
import runtime
class SetupTests(unittest.TestCase):
 def setUp(self):
  self.state=Path("test-scratch")
  self.r={"version":"4.6.2","rscript":"Rscript"}
 def test_present(self):
  with patch.object(runtime,"choose",return_value=self.r),patch.object(pre,"find_studio",return_value="rstudio"),patch.object(pre.subprocess,"run") as run:
   self.assertTrue(pre.ensure(self.state,install_missing=True)["RStudio"])
   run.assert_not_called()
 def test_provision_and_recheck(self):
  with patch.object(runtime,"choose",side_effect=[RuntimeError("absent"),self.r]),patch.object(runtime,"apply_runtime_change") as install,patch.object(pre,"find_studio",side_effect=[None,"rstudio.exe"]),patch.object(pre,"manager",return_value="winget"),patch.object(pre.subprocess,"run",return_value=Mock(returncode=0)) as run:
   result=pre.ensure(self.state,install_missing=True,interactive=False)
   install.assert_called_once_with("winget","install",True)
   run.assert_called_once_with(["winget","install","--id","Posit.RStudio","--exact","--source","winget"])
   self.assertEqual(result["RStudio"],"rstudio.exe")
 def test_end_of_input(self):
  with patch("builtins.input",side_effect=EOFError):
   self.assertFalse(pre.ask_install("Install?",True))
 def test_declined(self):
  with patch.object(runtime,"choose",return_value=self.r),patch.object(pre,"find_studio",return_value=None),patch.object(pre,"manager",return_value="winget"),patch("builtins.input",return_value="n"),patch.object(pre.subprocess,"run") as run:
   pre.ensure(self.state,interactive=True)
   run.assert_not_called()
 def test_no_false_success(self):
  with patch.object(runtime,"choose",return_value=self.r),patch.object(pre,"find_studio",return_value=None),patch.object(pre,"manager",return_value="brew"),patch.object(pre.subprocess,"run",return_value=Mock(returncode=0)):
   with self.assertRaises(RuntimeError):pre.ensure(self.state,install_missing=True)
 def test_r_only(self):
  with patch.object(runtime,"choose",return_value=self.r),patch.object(pre,"find_studio",return_value=None),patch.object(pre.subprocess,"run") as run:
   pre.ensure(self.state,install_missing=True,skip_studio=True)
   run.assert_not_called()
 def test_no_manager(self):
  with patch.object(runtime,"choose",side_effect=RuntimeError("absent")),patch.object(pre,"manager",return_value=None):
   with self.assertRaises(RuntimeError):pre.ensure(self.state,install_missing=True)
 def test_invalid_r_path(self):
  with patch.object(runtime,"choose",side_effect=RuntimeError("bad path")),patch.object(runtime,"apply_runtime_change") as run:
   with self.assertRaises(RuntimeError):pre.ensure(self.state,explicit="bad",install_missing=True)
   run.assert_not_called()
 def test_apple(self):
  with patch.object(pre.platform,"system",return_value="Darwin"):
   self.assertEqual(pre.studio_command("brew"),["brew","install","--cask","rstudio"])
   self.assertEqual(runtime.manager_command("brew","install"),["brew","install","--cask","r-app"])
 def test_linux(self):
  with patch.object(pre.os,"geteuid",return_value=1000,create=True):
   self.assertEqual(pre.studio_command("apt"),["sudo","apt","install","rstudio"])
   self.assertEqual(pre.studio_command("dnf"),["sudo","dnf","install","rstudio"])
if __name__=="__main__":unittest.main()
