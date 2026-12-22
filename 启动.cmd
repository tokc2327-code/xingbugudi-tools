@echo off
cd /d "%~dp0"
powershell.exe -NoProfile -Command "Start-Process -FilePath 'C:\Users\xxc\AppData\Local\Programs\Python\Python313\python.exe' -WorkingDirectory (Get-Location).Path -ArgumentList '-X utf8 tea.py' -Verb RunAs"
