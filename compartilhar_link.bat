@echo off
chcp 65001 >nul
title CondoGestao - Link Externo Temporario (Cloudflare Tunnel)

echo ====================================================================
echo   CondoGestao - Compartilhamento Seguro sem Abrir Porta no Roteador
echo ====================================================================
echo.

:: 1. Localiza o executavel do cloudflared
set "CF_CMD="
where cloudflared >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    set "CF_CMD=cloudflared"
) else if exist "C:\Program Files (x86)\cloudflared\cloudflared.exe" (
    set "CF_CMD=C:\Program Files (x86)\cloudflared\cloudflared.exe"
) else if exist "C:\Program Files\cloudflared\cloudflared.exe" (
    set "CF_CMD=C:\Program Files\cloudflared\cloudflared.exe"
) else if exist "%LOCALAPPDATA%\Microsoft\WinGet\Links\cloudflared.exe" (
    set "CF_CMD=%LOCALAPPDATA%\Microsoft\WinGet\Links\cloudflared.exe"
)

if "%CF_CMD%"=="" (
    echo [INFO] Instalando Cloudflare Tunnel ^(cloudflared^) via Winget...
    winget install --id Cloudflare.cloudflared -e --accept-package-agreements --accept-source-agreements
    if exist "C:\Program Files (x86)\cloudflared\cloudflared.exe" (
        set "CF_CMD=C:\Program Files (x86)\cloudflared\cloudflared.exe"
    ) else if exist "C:\Program Files\cloudflared\cloudflared.exe" (
        set "CF_CMD=C:\Program Files\cloudflared\cloudflared.exe"
    ) else (
        set "CF_CMD=cloudflared"
    )
)

:: 2. Verifica se o Backend (porta 8000) e o Frontend (porta 5173) ja estao rodando; se nao, inicia automaticamente
netstat -ano | findstr ":8000 " | findstr "LISTENING" >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo [INFO] Iniciando Backend Django na porta 8000...
    start "CondoGestao - Backend Django (Porta 8000)" cmd /k "cd /d %~dp0backend && run_backend.bat"
    timeout /t 3 /nobreak >nul
)

netstat -ano | findstr ":5173 " | findstr "LISTENING" >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo [INFO] Iniciando Frontend Vue na porta 5173...
    start "CondoGestao - Frontend Vue (Porta 5173)" cmd /k "cd /d %~dp0frontend && run_frontend.bat"
    timeout /t 4 /nobreak >nul
)

echo.
echo ====================================================================
echo   GERANDO LINK PUBLICO HTTPS...
echo   1. Aguarde alguns segundos ate aparecer o quadro com um link:
echo      https://xxxx-xxxx-xxxx.trycloudflare.com
echo   2. Copie esse link e envie para o seu amigo!
echo   3. Para ENCERRAR o acesso externo, basta fechar esta janela
echo      ou pressionar CTRL + C.
echo ====================================================================
echo.

"%CF_CMD%" tunnel --url http://localhost:5173

pause
