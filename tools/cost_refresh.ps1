# Optional, per-user refresh for Codex Desktop. No changes without -Enable or -Disable.
[CmdletBinding(DefaultParameterSetName = 'Preview', SupportsShouldProcess)]
param(
    [Parameter(Mandatory, ParameterSetName = 'Enable')][switch]$Enable,
    [Parameter(Mandatory, ParameterSetName = 'Disable')][switch]$Disable
)
$ErrorActionPreference = 'Stop'
$identity = [Security.Principal.WindowsIdentity]::GetCurrent()
$name = "AMP catalog refresh - $($identity.User.Value)"
$description = 'AMP cost setup. Refresh the managed model catalog once a day.'

if ($Enable -or $Disable) {
    $existing = Get-ScheduledTask -TaskPath '\' | Where-Object TaskName -eq $name
    if ($existing -and $existing.Description -ne $description) {
        throw "Unrelated task already exists: $name"
    }
    if ($Disable) {
        if ($existing -and $PSCmdlet.ShouldProcess($name, 'Remove daily refresh')) {
            Unregister-ScheduledTask -TaskPath '\' -TaskName $name -Confirm:$false
        }
        return
    }
    if ($existing) {
        throw "Refresh is already registered. Review the existing task before disabling or replacing it."
    }
}

$python = (Get-Command python.exe -CommandType Application | Select-Object -First 1).Source
$homePath = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME '.codex' }
$root = (Resolve-Path -LiteralPath $homePath).Path
$scriptPath = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot 'cost_setup.py')).Path
$arguments = '-I -B "{0}" --home "{1}" --refresh' -f $scriptPath, $root
$action = New-ScheduledTaskAction -Execute $python -Argument $arguments -WorkingDirectory $root
$trigger = New-ScheduledTaskTrigger -Daily -At '09:00'
$principal = New-ScheduledTaskPrincipal -UserId $identity.Name -LogonType Interactive -RunLevel Limited
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -MultipleInstances IgnoreNew
if (!$Enable) {
    $action | Select-Object Execute, Arguments, WorkingDirectory
    return
}
if ($PSCmdlet.ShouldProcess($name, 'Register daily refresh at 09:00 local time')) {
    & $python -I -B $scriptPath --home $root --refresh
    if ($LASTEXITCODE) { throw 'Refresh failed. Schedule unchanged.' }
    Register-ScheduledTask -TaskName $name -Description $description -Action $action -Trigger $trigger -Principal $principal -Settings $settings | Out-Null
    Get-ScheduledTask -TaskPath '\' -TaskName $name | Select-Object TaskName, State, Actions
}
