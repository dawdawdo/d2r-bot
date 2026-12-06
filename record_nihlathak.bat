@echo off
REM Record a Nihlathak run on ThroatCutter: the bot takes the Halls of Pain waypoint, then it's your turn.
REM Teleport to the Halls of Vaught stairs and LEFT-click them; when the Halls of Vaught has loaded press F9;
REM teleport to Nihlathak and press F10 once he is on screen (no need to fight). No walking, SINGLE
REM right-clicks ~1 s apart, automap ON. F12 = stop. D2R must be closed on GLaDOS.
cd /d "%~dp0"
git checkout tasks
git pull
REM --------------
REM 12-05 20:05: the old version played Blizzaga and moved her recording aside: put it back
git checkout -- maps\blizzaga_hell\nihlathak_route
set D2R_CHARACTER=ThroatCutter
"%USERPROFILE%\miniconda3\envs\d2r\python.exe" tools\record_route.py --nihlathak --players 1
REM hand the recording to GLaDOS
git add maps\throatcutter_hell\nihlathak_route
git commit -m "Nihlathak route recorded by Stephen on ThroatCutter (single clicks)"
git push
pause
