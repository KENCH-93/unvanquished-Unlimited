@echo off
echo === Serveur dedie Mod Anarchy (LAN) ===
echo.

REM Serveur HTTP pour le telechargement du mod (fenetre separee)
start "Pakserver HTTP" /d "C:\Users\Loann\Desktop\mon_mod\modpack" python -m http.server 8000

REM Serveur de jeu. Tous les flags "-" AVANT le premier "+".
cd /d "C:\dev\Unvanquished\build"
start "Serveur Unvanquished" daemonded.exe -libpath "C:\Users\Loann\Desktop\Unvanquished" -homepath "C:\dev\Unvanquished\build\home" -set fs_extrapaks mod-anarchy +set dedicated 2 +exec server.cfg +set sv_wwwBaseURL 192.168.1.15:8000 +map plat23

echo Serveur lance. En jeu, ouvre la console et tape : /connect 192.168.1.15
