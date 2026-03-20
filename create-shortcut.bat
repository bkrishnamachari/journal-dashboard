@echo off
:: Creates a "Project Dashboard" shortcut on your Desktop.
:: Run this once after cloning the repo.

set SCRIPT_DIR=%~dp0
set DESKTOP=%USERPROFILE%\Desktop

powershell -Command ^
  "$ws = New-Object -ComObject WScript.Shell;" ^
  "$sc = $ws.CreateShortcut('%DESKTOP%\Project Dashboard.lnk');" ^
  "$sc.TargetPath = '%SCRIPT_DIR%start-dashboard.bat';" ^
  "$sc.WorkingDirectory = '%SCRIPT_DIR%';" ^
  "$sc.WindowStyle = 7;" ^
  "$sc.Description = 'Project Journal Dashboard';" ^
  "$sc.IconLocation = 'shell32.dll,21';" ^
  "$sc.Save()"

echo.
echo  Shortcut created on your Desktop!
echo  Double-click "Project Dashboard" to launch.
echo.
pause
