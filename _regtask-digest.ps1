$bat = Join-Path $PSScriptRoot 'digest.bat'
$action = New-ScheduledTaskAction -Execute $bat -WorkingDirectory $PSScriptRoot
$trigger = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Sunday -At 9:00AM
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -DontStopOnIdleEnd
Register-ScheduledTask -TaskName 'sadaaalarz-weekly-digest' -Action $action -Trigger $trigger -Settings $settings -Force | Select-Object TaskName, State
