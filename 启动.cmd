@echo off
cd /d "%~dp0"
powershell.exe -NoProfile -Command "Start-Process -FilePath 'C:\Users\xxc\AppData\Local\Programs\Python\Python313\pythonw.exe' -WorkingDirectory (Get-Location).Path -ArgumentList '-X utf8 D:\codex\????\????\panel.py' -Verb RunAs"


