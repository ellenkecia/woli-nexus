@echo off
title Woli Nexus

echo.
echo  ██╗    ██╗ ██████╗ ██╗     ██╗    ███╗   ██╗███████╗██╗  ██╗██╗   ██╗███████╗
echo  ██║    ██║██╔═══██╗██║     ██║    ████╗  ██║██╔════╝╚██╗██╔╝██║   ██║██╔════╝
echo  ██║ █╗ ██║██║   ██║██║     ██║    ██╔██╗ ██║█████╗   ╚███╔╝ ██║   ██║███████╗
echo  ██║███╗██║██║   ██║██║     ██║    ██║╚██╗██║██╔══╝   ██╔██╗ ██║   ██║╚════██║
echo  ╚███╔███╔╝╚██████╔╝███████╗██║    ██║ ╚████║███████╗██╔╝ ██╗╚██████╔╝███████║
echo   ╚══╝╚══╝  ╚═════╝ ╚══════╝╚═╝    ╚═╝  ╚═══╝╚══════╝╚═╝  ╚═╝ ╚═════╝ ╚══════╝
echo.
echo  Iniciando Backend e Frontend...
echo.

:: Backend — FastAPI
start "Woli Nexus — Backend" cmd /k "cd /d D:\woli-nexus\backend && call venv\Scripts\activate && uvicorn app.main:app --reload --port 8000"

:: Aguarda 2 segundos para o backend subir primeiro
timeout /t 2 /nobreak >nul

:: Frontend — React + Vite
start "Woli Nexus — Frontend" cmd /k "cd /d D:\woli-nexus\frontend && npm run dev"

echo  Backend : http://localhost:8000
echo  Frontend: http://localhost:5173
echo  API Docs: http://localhost:8000/docs
echo.
echo  Pressione qualquer tecla para fechar este launcher...
pause >nul
