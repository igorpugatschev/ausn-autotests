param(
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$Command
)

$Utf8NoBom = [System.Text.UTF8Encoding]::new($false)
[Console]::InputEncoding = $Utf8NoBom
[Console]::OutputEncoding = $Utf8NoBom
$OutputEncoding = $Utf8NoBom
$env:PYTHONUTF8 = "1"
$env:PYTHONIOENCODING = "utf-8"

try {
    chcp.com 65001 > $null
} catch {
    # Some non-interactive hosts do not expose chcp; .NET and Python settings above are still enough.
}

if ($Command.Count -eq 0) {
    Write-Output "UTF-8 console configured for this PowerShell session."
    Write-Output "PYTHONUTF8=1"
    Write-Output "PYTHONIOENCODING=utf-8"
    return
}

$Executable = $Command[0]
$Arguments = @()
if ($Command.Count -gt 1) {
    $Arguments = $Command[1..($Command.Count - 1)]
}

& $Executable @Arguments
$ExitCode = $LASTEXITCODE
if ($null -ne $ExitCode) {
    exit $ExitCode
}
if (-not $?) {
    exit 1
}
