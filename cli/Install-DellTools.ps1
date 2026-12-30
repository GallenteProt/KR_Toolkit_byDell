<#
.SYNOPSIS
Adds this portable DellTools directory to the current user's Windows PATH.
.DESCRIPTION
Keep the script next to DellTools.cmd. It uses the script's directory, not
the working directory. It does not change the
machine or process PATH. Start a new terminal or agent after installation.
.EXAMPLE
.\Install-DellTools.ps1 -WhatIf
.EXAMPLE
.\Install-DellTools.ps1
#>
[CmdletBinding(SupportsShouldProcess, ConfirmImpact = 'Low')]
param()

$ErrorActionPreference = 'Stop'
$launcher = Join-Path -Path $PSScriptRoot -ChildPath 'DellTools.cmd'
if (-not (Test-Path -LiteralPath $launcher -PathType Leaf)) {
    throw "DellTools.cmd was not found next to this script: $launcher"
}
if ($PSScriptRoot.Contains(';')) {
    throw "Cannot add a directory containing a semicolon to PATH: $PSScriptRoot"
}

function Get-ComparablePath([string] $Entry) {
    if ($Entry.Length -ge 2 -and $Entry.StartsWith('"') -and $Entry.EndsWith('"')) {
        $Entry = $Entry.Substring(1, $Entry.Length - 2)
    }
    # Relative entries do not reliably point to this directory across processes.
    if ($Entry -notmatch '^(?:[A-Za-z]:[\\/]|[\\/]{2}[^\\/])') {
        return
    }
    try {
        [IO.Path]::GetFullPath($Entry.Replace('/', '\')).TrimEnd('\')
    }
    catch [ArgumentException], [NotSupportedException], [IO.PathTooLongException] {
        # Keep malformed existing entries unchanged, but do not match them.
    }
}

function Get-PathUpdateValue([string] $Raw, [Microsoft.Win32.RegistryValueKind] $Kind, [string] $Directory) {
    if ($Kind -notin @([Microsoft.Win32.RegistryValueKind]::String, [Microsoft.Win32.RegistryValueKind]::ExpandString)) {
        throw "Cannot update HKCU\Environment\Path: unexpected registry value type $Kind."
    }

    $candidate = Get-ComparablePath $Directory
    $comparison = $Raw
    if ($Kind -eq [Microsoft.Win32.RegistryValueKind]::ExpandString) {
        $comparison = [Environment]::ExpandEnvironmentVariables($comparison)
    }
    foreach ($entry in ($comparison -split ';')) {
        if ([string]::Equals((Get-ComparablePath $entry), $candidate, [StringComparison]::OrdinalIgnoreCase)) {
            return
        }
    }

    if ($Kind -eq [Microsoft.Win32.RegistryValueKind]::ExpandString -and $Directory -match '%[^%]+%') {
        throw "Cannot append a directory containing an environment variable reference to an expandable PATH: $Directory"
    }
    $updated = $Directory
    if (-not [string]::IsNullOrEmpty($Raw)) {
        $updated = $Raw + ';' + $Directory
    }
    [pscustomobject] @{ Value = $updated; Kind = $Kind }
}

function Get-PathUpdate([Microsoft.Win32.RegistryKey] $Key, [string] $Directory) {
    $kind = [Microsoft.Win32.RegistryValueKind]::ExpandString
    $raw = $null
    if ($null -ne $Key -and $Key.GetValueNames() -contains 'Path') {
        $kind = $Key.GetValueKind('Path')
        $raw = $Key.GetValue('Path', $null, [Microsoft.Win32.RegistryValueOptions]::DoNotExpandEnvironmentNames)
    }
    Get-PathUpdateValue $raw $kind $Directory
}

$userEnvironment = [Microsoft.Win32.Registry]::CurrentUser.OpenSubKey('Environment')
try {
    $update = Get-PathUpdate $userEnvironment $PSScriptRoot
}
finally {
    if ($null -ne $userEnvironment) { $userEnvironment.Dispose() }
}
if ($null -eq $update) {
    Write-Output "Already on user PATH: $PSScriptRoot"
    if (-not $PSCmdlet.ShouldProcess('Windows', 'Notify applications of the existing user PATH')) { return }
} else {
    if (-not $PSCmdlet.ShouldProcess('HKCU\Environment\Path', "Append directory '$PSScriptRoot'")) { return }
    $userEnvironment = [Microsoft.Win32.Registry]::CurrentUser.CreateSubKey('Environment')
    try {
        # Re-read after confirmation rather than writing the earlier snapshot.
        $update = Get-PathUpdate $userEnvironment $PSScriptRoot
        if ($null -eq $update) {
            Write-Output "Already on user PATH: $PSScriptRoot"
        } else {
            $userEnvironment.SetValue('Path', $update.Value, $update.Kind)
            Write-Output "Added to user PATH: $PSScriptRoot"
        }
    }
    finally {
        $userEnvironment.Dispose()
    }
}

try {
    if (-not ('DellTools.PathNotification' -as [type])) {
        Add-Type -Namespace DellTools -Name PathNotification -MemberDefinition @'
[System.Runtime.InteropServices.DllImport("user32.dll", CharSet = System.Runtime.InteropServices.CharSet.Unicode)]
public static extern System.IntPtr SendMessageTimeout(System.IntPtr window, uint message,
    System.UIntPtr wParam, string setting, uint flags, uint timeout, out System.UIntPtr result);
'@
    }
    $result = [UIntPtr]::Zero
    # HWND_BROADCAST, WM_SETTINGCHANGE, SMTO_ABORTIFHUNG.
    $sent = [DellTools.PathNotification]::SendMessageTimeout([IntPtr] 0xffff, 0x1a,
        [UIntPtr]::Zero, 'Environment', 0x2, 250, [ref] $result)
    if ($sent -eq [IntPtr]::Zero) { throw 'Windows notification timed out or failed.' }
} catch {
    Write-Warning 'User PATH is saved. If a new terminal still has the old PATH, sign out of Windows and back in.'
}
