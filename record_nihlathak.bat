@echo off
REM Record one Nihlathak run on Blizzaga: the bot takes the waypoint to the Halls of Pain, then it is your turn.
REM Teleport to the Halls of Vaught stairs and LEFT-click them; when the Halls of Vaught has loaded press F9; teleport to
REM Nihlathak and press F10 once he is on screen (no need to fight). No walking, SINGLE right-clicks ~1 s apart (no
REM holding), automap off. F12 = stop. D2R must be closed on GLaDOS.
cd /d "%~dp0"
git checkout tasks
git pull
"%USERPROFILE%\miniconda3\envs\d2r\python.exe" tools\record_route.py --nihlathak --players 1
REM hand the recording to GLaDOS
git add maps\blizzaga_hell\nihlathak_route
git commit -m "Nihlathak route recorded by Stephen (single clicks)"
git push
pause
