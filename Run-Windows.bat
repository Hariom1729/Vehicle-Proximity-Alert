@echo off
setlocal
cd /d "%~dp0"
title Vehicle Proximity Alert

echo ========================================
echo Vehicle Proximity Alert - Windows setup
echo ========================================
echo.

if not exist "proximity_alert.py" goto missing_files
if not exist "requirements.txt" goto missing_files
if not exist "video.mp4" goto missing_video
if not exist "yolov4-tiny.cfg" goto missing_files
if not exist "yolov4-tiny.weights" goto missing_files
if not exist "coco.names" goto missing_files

rem Use a Windows-only environment so a copied macOS environment is never reused.
if exist ".venv-windows\Scripts\python.exe" goto install_dependencies
if exist ".python-windows\python.exe" goto create_environment

echo Downloading Python 3.13 for Windows (64-bit)...
set "INSTALLER=%TEMP%\vehicle-proximity-python-3.13.7.exe"
powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "try { [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12; Invoke-WebRequest -UseBasicParsing 'https://www.python.org/ftp/python/3.13.7/python-3.13.7-amd64.exe' -OutFile $env:INSTALLER } catch { Write-Error $_; exit 1 }"
if errorlevel 1 goto download_failed

echo Installing Python in the project folder...
start "" /wait "%INSTALLER%" /quiet InstallAllUsers=0 PrependPath=0 Include_launcher=0 Include_test=0 Include_pip=1 TargetDir="%CD%\.python-windows"
if errorlevel 1 goto python_install_failed
if not exist ".python-windows\python.exe" goto python_install_failed

del "%INSTALLER%" >nul 2>&1

:create_environment
echo Creating virtual environment...
".python-windows\python.exe" -m venv ".venv-windows"
if errorlevel 1 goto environment_failed

:install_dependencies
echo Installing Python dependencies. This may take a few minutes...
".venv-windows\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto dependencies_failed

echo.
echo Starting video.mp4. Press Q in the video window to stop.
echo.
".venv-windows\Scripts\python.exe" proximity_alert.py
if errorlevel 1 goto run_failed

echo.
echo Video processing finished.
pause
exit /b 0

:missing_video
echo ERROR: video.mp4 was not found in the project folder.
echo Put your video in this folder and name it video.mp4.
goto fail

:missing_files
echo ERROR: Project files are missing. Copy the complete project folder,
echo including the model files and requirements.txt, to this computer.
goto fail

:download_failed
echo ERROR: Could not download Python. Check your internet connection and try again.
goto fail

:python_install_failed
echo ERROR: Python installation failed. Check the Windows installer messages and try again.
goto fail

:environment_failed
echo ERROR: Could not create the Python virtual environment.
goto fail

:dependencies_failed
echo ERROR: Could not install the dependencies. Check your internet connection and try again.
goto fail

:run_failed
echo ERROR: The program stopped. See the message above for details.
goto fail

:fail
echo.
pause
exit /b 1
