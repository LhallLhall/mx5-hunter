# Registers a daily Windows Task Scheduler job for the MX-5 RF Hunter.
# Usage:  powershell -ExecutionPolicy Bypass -File install_task.ps1 [-Time 8:00AM]
# Remove: Unregister-ScheduledTask -TaskName "MX5 RF Hunter" -Confirm:$false
param([string]$Time = "8:00AM")

$dir = Split-Path -Parent $MyInvocation.MyCommand.Path
$py = (Get-Command pythonw.exe -ErrorAction SilentlyContinue).Source
if (-not $py) { $py = (Get-Command python.exe).Source }

$action   = New-ScheduledTaskAction -Execute $py -Argument "`"$dir\run_hunt.py`"" -WorkingDirectory $dir
$trigger  = New-ScheduledTaskTrigger -Daily -At $Time
# WakeToRun: wake from sleep. StartWhenAvailable: if the PC was off, run as soon as it's back on.
$settings = New-ScheduledTaskSettingsSet -WakeToRun -StartWhenAvailable -AllowStartIfOnBatteries `
            -DontStopIfGoingOnBatteries -RunOnlyIfNetworkAvailable -ExecutionTimeLimit (New-TimeSpan -Minutes 30)
# Runs as you, only while logged in, so desktop notifications can appear.
$principal = New-ScheduledTaskPrincipal -UserId "$env:USERDOMAIN\$env:USERNAME" -LogonType Interactive

Register-ScheduledTask -TaskName "MX5 RF Hunter" -Action $action -Trigger $trigger -Settings $settings `
    -Principal $principal -Description "Daily MX-5 RF GT manual listing sweep" -Force | Out-Null
Write-Host "Scheduled 'MX5 RF Hunter' daily at $Time using $py"
