@echo off
taskkill /f /im chrome.exe 2>nul
timeout /t 2 >nul
start "" "C:\Program Files\Google\Chrome\Application\chrome.exe" --remote-debugging-port=9222 --user-data-dir="C:\Users\Lance\AppData\Local\Google\Chrome\User Data"
