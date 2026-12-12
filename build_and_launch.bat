@echo off
echo === Build + Launch Mod Anarchy 0.56.1 ===
echo.

REM 0. MSYS2 toolchain (make + MinGW g++) - not in the default Windows PATH
if not exist "C:\msys64\usr\bin\make.exe" (
    echo ERREUR: C:\msys64\usr\bin\make.exe introuvable - installer MSYS2 ou corriger le chemin.
    pause
    exit /b 1
)
set "PATH=C:\msys64\mingw64\bin;C:\msys64\usr\bin;%PATH%"
REM MSYS rewrites TMP to a POSIX path that the compiler rejects ("Cannot create temporary file in C:\WINDOWS\")
set "TMP=%LOCALAPPDATA%\Temp"
set "TEMP=%LOCALAPPDATA%\Temp"

REM 1. Compile
echo [1/4] Compilation des DLLs...
cd /d "C:\dev\Unvanquished\build"
make -j4 cgame-native-dll sgame-native-dll
if errorlevel 1 (
    echo ERREUR: Compilation echouee!
    pause
    exit /b 1
)

REM 2. Sync data
echo [2/4] Sync des fichiers data...
robocopy "C:\dev\Unvanquished\unvanquished_src.dpkdir" "C:\UnvClientHome\pkg\unvanquished_src.dpkdir" /e /purge /njh /njs /ndl /nc /ns >nul

REM 3. Copy DLLs
echo [3/4] Copie des DLLs...
copy /Y "C:\dev\Unvanquished\build\cgame-native-dll.dll" "C:\Users\Loann\Desktop\Unvanquished\" >nul
copy /Y "C:\dev\Unvanquished\build\sgame-native-dll.dll" "C:\Users\Loann\Desktop\Unvanquished\" >nul

REM 4. Launch
echo [4/4] Lancement du jeu...
cd /d "C:\Users\Loann\Desktop\Unvanquished"
start "" daemon.exe -homepath "C:\UnvClientHome" -libpath "C:\Users\Loann\Desktop\Unvanquished" +set vm.sgame.type 3 +set vm.cgame.type 3 +set g_instantBuild 1 +devmap plat23
