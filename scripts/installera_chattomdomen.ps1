# Local only, runs as the interactive user without elevation or a saved password.
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')).Path
$python = (Resolve-Path -LiteralPath (Join-Path $root '.venv\Scripts\python.exe')).Path
$pythonw = (Resolve-Path -LiteralPath (Join-Path $root '.venv\Scripts\pythonw.exe')).Path
$taskName = 'ContentEngine-Filmomdomen'
$who = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
$action = New-ScheduledTaskAction -Execute $pythonw -Argument '-B -X utf8 scripts\chattomdomen.py' -WorkingDirectory $root
$trigger = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) -RepetitionInterval (New-TimeSpan -Minutes 1)
$principal = New-ScheduledTaskPrincipal -UserId $who -LogonType Interactive -RunLevel Limited
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 30)
$old = Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue
if ($old -and ($old.Actions.WorkingDirectory -ne $root -or $old.Actions.Arguments -ne $action.Arguments)) {
    throw 'Task name already used by another installation.'
}
& $python -B -X utf8 (Join-Path $PSScriptRoot 'chattomdomen.py') --starta
if ($LASTEXITCODE -ne 0) { throw 'Initial import failed.' }
Register-ScheduledTask -TaskName $taskName -Principal $principal -Action $action -Trigger $trigger -Settings $settings -Description 'Content Engine: local film feedback from Claude Code and Codex' -Force | Out-Null
Start-ScheduledTask -TaskName $taskName
Get-ScheduledTaskInfo -TaskName $taskName | Select-Object LastRunTime, LastTaskResult, NextRunTime
