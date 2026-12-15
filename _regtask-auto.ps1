# Registers a daily Windows Task Scheduler task for the auto-articles pipeline.
# Uses the ASCII junction path C:\hisha-dev (the real repo path contains Arabic characters).

$TaskName   = "sadaaalarz-auto-articles"
$BatPath    = "C:\hisha-dev\sadaaalarz\auto-articles.bat"
$WorkingDir = "C:\hisha-dev\sadaaalarz"
$RunLevel   = "Limited"
$TriggerAt  = "06:00"

# Sanity checks
if (-not (Test-Path -LiteralPath $BatPath)) {
    Write-Error "Batch file not found at $BatPath. Ensure the C:\hisha-dev junction exists."
    exit 1
}

# Remove existing task if present
$existing = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
if ($existing) {
    Write-Host "Removing existing task '$TaskName'..."
    Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false
}

$action = New-ScheduledTaskAction -Execute $BatPath -WorkingDirectory $WorkingDir

$trigger = New-ScheduledTaskTrigger -Daily -At $TriggerAt

$settings = New-ScheduledTaskSettingsSet `
    -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries `
    -StartWhenAvailable `
    -ExecutionTimeLimit (New-TimeSpan -Hours 1)

$principal = New-ScheduledTaskPrincipal `
    -UserId $env:USERNAME `
    -LogonType Interactive `
    -RunLevel $RunLevel

Register-ScheduledTask `
    -TaskName $TaskName `
    -Action $action `
    -Trigger $trigger `
    -Settings $settings `
    -Principal $principal `
    -Description "Daily edition generator for sadaalarz.com" | Out-Null

Write-Host "Task '$TaskName' registered."
Write-Host "  Action:      $BatPath"
Write-Host "  WorkingDir:  $WorkingDir"
Write-Host "  Schedule:    Daily at $TriggerAt"
Write-Host "  RunLevel:    $RunLevel"

# Verify
Get-ScheduledTask -TaskName $TaskName | Format-List TaskName, State
