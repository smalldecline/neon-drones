@echo off
rem Starts the Epic-signed game program that ships in this folder.
set "EXE=%~dp0Engine\Binaries\Win64\UnrealGame-Win64-Shipping.exe"
if not exist "%EXE%" (
  echo Game files not found. Extract the whole zip first and keep this file next to the Engine folder.
  pause
  exit /b 1
)
for /d %%D in ("%~dp0*") do if /i not "%%~nxD"=="Engine" if exist "%%D\Content\Paks" start "" "%EXE%" "%%D\%%~nxD.uproject"
