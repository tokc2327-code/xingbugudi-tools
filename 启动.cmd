@echo off
setlocal
cd /d "%~dp0"
powershell.exe -NoProfile -Command "$p=Join-Path (Get-Location).Path 'panel.py'; $exe=Join-Path $env:LOCALAPPDATA 'Programs\Python\Python313\pythonw.exe'; Start-Process -FilePath $exe -ArgumentList ('-X utf8 '+[char]34+$p+[char]34) -WorkingDirectory (Get-Location).Path -Verb RunAs"
