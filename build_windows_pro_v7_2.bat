@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo Installing build dependencies...
python -m pip install --upgrade pip
python -m pip install pyinstaller pystray pillow

echo.
echo Building executable...
pyinstaller --noconfirm --onefile --windowed --name DesktopTodoPro_v7_2 todo_desktop_widget_pro_v7_2.py

echo.
echo Done.
echo EXE path: dist\DesktopTodoPro_v7_2.exe
pause
