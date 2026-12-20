@echo off
setlocal
cd /d %~dp0
py -3 -m pip install --upgrade pip pyinstaller pillow
py -3 scripts\make_icon.py
py -3 -m PyInstaller --clean --noconfirm driverforge.spec
echo.
echo Built: dist\DriverForge.exe
pause
