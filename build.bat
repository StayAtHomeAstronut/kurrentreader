@echo off
rem Builds KurrentReader-Setup.exe. Run once on a Windows PC with internet access.
rem Needs: Python 3.12 (python.org) and Inno Setup 6 (winget install JRSoftware.InnoSetup)
cd /d "%~dp0"

if not exist "models\kurrent.safetensors" goto nomodels
if not exist "models\segment.safetensors" goto nomodels

py -3.12 --version >nul 2>&1
if errorlevel 1 goto nopython

echo === 1/5 Creating build environment
if not exist build-env\Scripts\python.exe py -3.12 -m venv build-env
if errorlevel 1 goto failed
build-env\Scripts\python.exe -m pip install --upgrade pip
if errorlevel 1 goto failed

echo === 2/5 Installing packages (large download, takes a while)
build-env\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto failed
build-env\Scripts\python.exe -m pip install --no-deps kraken==7.2
if errorlevel 1 goto failed

echo === 3/5 Making the spelling word list
build-env\Scripts\python.exe build_wordlist.py
if errorlevel 1 goto failed

echo === 4/5 Bundling the app
build-env\Scripts\python.exe -m PyInstaller --noconfirm --clean KurrentReader.spec
if errorlevel 1 goto failed

echo === 5/5 Building the installer
set "ISCC="
if exist "%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe" set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"
if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if exist "%ProgramFiles%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe"
if "%ISCC%"=="" goto noinno
"%ISCC%" installer.iss
if errorlevel 1 goto failed

echo.
echo DONE. Your installer is: %~dp0installer\KurrentReader-Setup.exe
goto end

:nomodels
echo The models folder must contain kurrent.safetensors and segment.safetensors.
goto end
:nopython
echo Python 3.12 was not found. Install it from python.org (tick "Add python.exe to PATH"), then run this again.
goto end
:noinno
echo.
echo The app is bundled in dist\KurrentReader, but Inno Setup 6 is missing.
echo Install it with:  winget install JRSoftware.InnoSetup   then run this file again.
goto end
:failed
echo.
echo Build failed. Scroll up for the first red error message.
:end
pause
