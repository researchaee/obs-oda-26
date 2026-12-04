@echo off
rem Atualizacao semanal das fontes do observatorio, corrida no PC.
rem Alternativa ao workflow .github/workflows/fontes-semanais.yml, para as fontes que
rem recusem os servidores do GitHub. Pode correr-se a mao (duplo clique) ou pela Tarefa
rem Agendada "Observatorio Maizoryza\Fontes semanais" (criada por instalar_fontes.bat).
rem Uso: fontes_semanal.bat            -> todas as fontes
rem      fontes_semanal.bat cme mapa   -> so algumas (nomes em update_other_sources.py --listar)
setlocal EnableExtensions
chcp 65001 >nul
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"

set "REGISTO_DIR=%LOCALAPPDATA%\ObservatorioMaizoryza"
if not exist "%REGISTO_DIR%" mkdir "%REGISTO_DIR%"
set "LOG=%REGISTO_DIR%\fontes.log"

for /f %%d in ('powershell -NoProfile -Command "Get-Date -Format yyyy-MM-dd"') do set "HOJE=%%d"
echo.>>"%LOG%"
echo ===== %HOJE% %TIME% =====>>"%LOG%"

cd /d "%~dp0..\.." || goto falha
set "PY="
py -3 --version >nul 2>&1 && set "PY=py -3"
if not defined PY (python --version >nul 2>&1 && set "PY=python")
if not defined PY (echo Python nao encontrado.>>"%LOG%" & goto falha)

set TENTATIVA=1
:inicio
echo [tentativa %TENTATIVA%] git pull>>"%LOG%"
git pull --rebase --autostash >>"%LOG%" 2>&1 || goto falha

if "%~1"=="" (
  echo --- Cotacoes ISMEA, Sevilla, Binefar e Comissao Europeia>>"%LOG%"
  %PY% precos-arroz\tools\observatorio\update_market_quotes.py >>"%LOG%" 2>&1
)
echo --- Restantes fontes>>"%LOG%"
%PY% precos-arroz\tools\observatorio\update_other_sources.py %* >>"%LOG%" 2>&1

git add observatorio-maizoryza/observatory-data.json >>"%LOG%" 2>&1
git diff --cached --quiet && (echo Sem alteracoes para guardar.>>"%LOG%" & goto fim)
git commit -m "Fontes semanais: atualizacao de %HOJE% no PC" >>"%LOG%" 2>&1 || goto falha
git push >>"%LOG%" 2>&1 && goto fim

rem O push falhou: entretanto houve outra gravacao. Desfaz o nosso commit (--keep nao toca
rem noutras alteracoes por gravar), repoe so o ficheiro de dados e repete tudo uma vez.
echo Push recusado; a repetir a partir da versao mais recente.>>"%LOG%"
git reset --keep HEAD~1 >>"%LOG%" 2>&1 || goto falha
git checkout HEAD -- observatorio-maizoryza/observatory-data.json >>"%LOG%" 2>&1 || goto falha
if %TENTATIVA%==2 goto falha
set TENTATIVA=2
goto inicio

:fim
echo OK>>"%LOG%"
exit /b 0

:falha
echo FALHOU (ver acima)>>"%LOG%"
exit /b 1
