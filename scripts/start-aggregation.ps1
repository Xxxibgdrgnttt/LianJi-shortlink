param(
    [string]$JavaHome = "C:\Users\刘晨·添\.jdks\ms-17.0.18",
    [string]$ShortLinkDomain = "localhost:8003"
)

$ErrorActionPreference = "Stop"
$projectRoot = Split-Path -Parent $PSScriptRoot
$jarPath = Join-Path $projectRoot "aggregation\target\shortlink-aggregation.jar"
$logDirectory = Join-Path $projectRoot "aggregation\target"
$javaPath = Join-Path $JavaHome "bin\java.exe"

if (-not (Test-Path -LiteralPath $jarPath)) {
    throw "Missing application jar: $jarPath. Run the Maven package command first."
}
if (-not (Test-Path -LiteralPath $javaPath)) {
    throw "Missing Java executable: $javaPath"
}

$securePassword = Read-Host -AsSecureString "MYSQL_PASSWORD"
$env:MYSQL_PASSWORD = [System.Net.NetworkCredential]::new("", $securePassword).Password
$env:SHORT_LINK_DOMAIN = $ShortLinkDomain

$process = Start-Process `
    -FilePath $javaPath `
    -ArgumentList "-jar", $jarPath `
    -WorkingDirectory $projectRoot `
    -RedirectStandardOutput (Join-Path $logDirectory "aggregation.stdout.log") `
    -RedirectStandardError (Join-Path $logDirectory "aggregation.stderr.log") `
    -WindowStyle Hidden `
    -PassThru

Set-Content -LiteralPath (Join-Path $logDirectory "aggregation.pid") -Value $process.Id
Write-Host "Started aggregation with PID $($process.Id)"
Write-Host "Logs: $(Join-Path $logDirectory 'aggregation.stdout.log')"
