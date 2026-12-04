@echo off
REM Record one Summoner run on Blizzaga: the bot takes the Act 1 waypoint to the Arcane Sanctuary, then it is your turn.
REM Teleport to the Summoner, hover him for a second, kill him. F10 = done, F12 = stop. D2R must be closed on GLaDOS.
cd /d "%~dp0"
git checkout tasks
git pull
"%USERPROFILE%\miniconda3\envs\d2r\python.exe" tools\record_route.py --summoner --players 1
REM hand the recording to GLaDOS
git add maps\blizzaga_hell\summoner_route
git commit -m "Summoner route recorded by Stephen"
git push
pause
