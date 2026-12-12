@echo off
echo === Mod Anarchy - Unvanquished 0.56.1 ===
echo.

REM 1. Sync data files
echo [1/3] Sync des fichiers data...
robocopy "C:\dev\Unvanquished\unvanquished_src.dpkdir" "C:\UnvClientHome\pkg\unvanquished_src.dpkdir" /e /purge /njh /njs /ndl /nc /ns >nul

REM 2. Copy DLLs
echo [2/3] Copie des DLLs...
copy /Y "C:\dev\Unvanquished\build\cgame-native-dll.dll" "C:\Users\Loann\Desktop\Unvanquished\" >nul
copy /Y "C:\dev\Unvanquished\build\sgame-native-dll.dll" "C:\Users\Loann\Desktop\Unvanquished\" >nul

REM 3. Launch
echo [3/3] Lancement du jeu...
cd /d "C:\Users\Loann\Desktop\Unvanquished"
start "" daemon.exe -homepath "C:\UnvClientHome" -libpath "C:\Users\Loann\Desktop\Unvanquished" +set vm.sgame.type 3 +set vm.cgame.type 3 +set g_instantBuild 1 +devmap plat23
