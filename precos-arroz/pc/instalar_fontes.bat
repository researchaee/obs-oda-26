@echo off
rem Cria no PC a tarefa agendada "Observatorio Maizoryza\Fontes semanais" (tercas-feiras, 10:00).
rem So e preciso se o workflow do GitHub "Fontes semanais" falhar em fontes que recusam o GitHub.
rem Pode repetir-se sem problema. Antes: os ficheiros novos ja tem de estar no GitHub.
setlocal EnableExtensions
chcp 65001 >nul
set "REPO=%USERPROFILE%\obs-oda-26"
if not exist "%REPO%\.git" set "REPO=%~dp0..\.."
cd /d "%REPO%" || goto erro
echo Copia usada: %CD%
git pull --rebase --autostash || goto erro
if not exist "precos-arroz\pc\fontes_semanal.bat" (echo Os ficheiros novos ainda nao estao no GitHub. & goto erro)
powershell -NoProfile -ExecutionPolicy Bypass -File "%CD%\precos-arroz\pc\criar_tarefa_fontes.ps1" -Repo "%CD%" || goto erro
echo.
echo Feito. Registo de cada execucao: %LOCALAPPDATA%\ObservatorioMaizoryza\fontes.log
pause
exit /b 0
:erro
echo Algo falhou no passo acima. Copie esta janela e envie ao Claude.
pause
exit /b 1
