from pathlib import Path
import subprocess,sys
assets='alltab bowl continue cup done drink emptytop fish-special five flowers fruit gold-pot goldtext minusmark quantities receipt reward skip soup-purple soup-normal soup-gold soup-slots soup soupname start tabflower tabs tea teacup yunguo'.split()
files=[n+'.png' for n in assets]+['teacup.ico']
args=['--onefile','--windowed','--clean','--noconfirm','--icon=teacup.ico','--name=云果烹饪助手']
for f in files:
    assert Path(f).is_file(),f
    args.extend(['--add-data',f+';.'])
subprocess.run([sys.executable,'-m','PyInstaller',*args,'panel.py'],check=True)
import tempfile,shutil
with tempfile.TemporaryDirectory() as folder:
    standalone=shutil.copy('dist/云果烹饪助手.exe',folder)
    subprocess.run([standalone,'--self-test'],cwd=folder,check=True,timeout=45)
print('EXE PASS')
