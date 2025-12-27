@echo off
echo Downloading external resources...
echo.

python download_external_resources.py

if %errorlevel% neq 0 (
    echo.
    echo Error: Python not found or script failed.
    echo Make sure Python is installed and in your PATH.
    pause
)



