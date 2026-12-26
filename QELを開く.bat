@echo off
where pythonw >nul 2>nul && (start "" pythonw "%~dp0mado.py" & exit /b)
where pyw >nul 2>nul && (start "" pyw "%~dp0mado.py" & exit /b)
echo Python was not found. Please install Python 3.10 or later from https://www.python.org/
pause
