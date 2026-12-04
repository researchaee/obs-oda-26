# Cria (ou atualiza) a tarefa agendada das fontes semanais. Chamado por instalar_fontes.bat.
param([Parameter(Mandatory)][string]$Repo)
$bat = Join-Path $Repo 'precos-arroz\pc\fontes_semanal.bat'
if (-not (Test-Path $bat)) { throw "Nao encontrei $bat" }
$acao = New-ScheduledTaskAction -Execute 'cmd.exe' -Argument "/c `"`"$bat`"`"" -WorkingDirectory $Repo
$quando = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Tuesday -At '10:00'
$opcoes = New-ScheduledTaskSettingsSet -StartWhenAvailable -RunOnlyIfNetworkAvailable `
  -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Minutes 30)
Register-ScheduledTask -TaskPath '\Observatorio Maizoryza\' -TaskName 'Fontes semanais' `
  -Action $acao -Trigger $quando -Settings $opcoes -Force `
  -Description 'Atualizacao semanal das cotacoes e estatisticas do Observatorio Maizoryza. Registo em %LOCALAPPDATA%\ObservatorioMaizoryza\fontes.log' | Out-Null
Write-Host "Tarefa criada: \Observatorio Maizoryza\Fontes semanais (tercas, 10:00)"
