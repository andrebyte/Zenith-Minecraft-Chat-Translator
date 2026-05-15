@echo off
title Zenith Translator Launcher
echo Starting Zenith Translator...
python gui_translator.py
if %errorlevel% neq 0 (
    echo.
    echo [!] Application failed to start. 
    echo Make sure you have installed requirements: pip install -r requirements.txt
    pause
)
