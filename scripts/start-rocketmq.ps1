param(
    [string]$JavaHome = "C:\Users\刘晨·添\.jdks\ms-17.0.18",
    [string]$RocketMqHome = "",
    [string]$RuntimeHome = "C:\tmp\shortlink-rocketmq"
)

$ErrorActionPreference = "Stop"
$projectRoot = Split-Path -Parent $PSScriptRoot

if ([string]::IsNullOrWhiteSpace($RocketMqHome)) {
    $RocketMqHome = Join-Path $projectRoot ".cache\rocketmq\rocketmq-all-5.3.2-bin-release"
}

$nameServerCmd = Join-Path $RocketMqHome "bin\mqnamesrv.cmd"
$brokerCmd = Join-Path $RocketMqHome "bin\mqbroker.cmd"
$adminCmd = Join-Path $RocketMqHome "bin\mqadmin.cmd"
$javaExe = Join-Path $JavaHome "bin\java.exe"

if (-not (Test-Path -LiteralPath $nameServerCmd)) {
    throw "Missing RocketMQ distribution: $RocketMqHome"
}
if (-not (Test-Path -LiteralPath $javaExe)) {
    throw "Missing Java executable: $javaExe"
}

$storeRoot = Join-Path $RuntimeHome "store"
$brokerConfig = Join-Path $RuntimeHome "broker.conf"
$pidDirectory = Join-Path $RuntimeHome "launcher-pids"
New-Item -ItemType Directory -Force -Path $storeRoot | Out-Null
New-Item -ItemType Directory -Force -Path $pidDirectory | Out-Null

@"
brokerClusterName=DefaultCluster
brokerName=broker-a
brokerId=0
deleteWhen=04
fileReservedTime=48
brokerRole=ASYNC_MASTER
flushDiskType=ASYNC_FLUSH
namesrvAddr=127.0.0.1:9876
listenPort=10911
brokerIP1=127.0.0.1
autoCreateTopicEnable=true
autoCreateSubscriptionGroup=true
storePathRootDir=$($storeRoot.Replace('\', '/'))
storePathCommitLog=$(($storeRoot + '\commitlog').Replace('\', '/'))
"@ | Set-Content -LiteralPath $brokerConfig -Encoding ascii

$env:ROCKETMQ_HOME = $RocketMqHome
$env:JAVA_HOME = $JavaHome
$env:Path = "$(Join-Path $JavaHome 'bin');$env:Path"
$env:JAVA_OPT_EXT = "-Dfile.encoding=UTF-8 -Duser.home=$($RuntimeHome.Replace('\', '/')) -Xms256m -Xmx512m -XX:MaxDirectMemorySize=512m"

function Test-TcpPort {
    param([string]$TargetHost, [int]$Port)
    $client = [System.Net.Sockets.TcpClient]::new()
    try {
        $task = $client.ConnectAsync($TargetHost, $Port)
        return $task.Wait(1000) -and $client.Connected
    } catch {
        return $false
    } finally {
        $client.Dispose()
    }
}

function Wait-TcpPort {
    param([string]$TargetHost, [int]$Port, [int]$TimeoutSeconds)
    $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
    while ((Get-Date) -lt $deadline) {
        if (Test-TcpPort -TargetHost $TargetHost -Port $Port) {
            return $true
        }
        Start-Sleep -Milliseconds 500
    }
    return $false
}

if (-not (Test-TcpPort -TargetHost "127.0.0.1" -Port 9876)) {
    $nameServerProcess = Start-Process `
        -FilePath $nameServerCmd `
        -WorkingDirectory $RocketMqHome `
        -WindowStyle Hidden `
        -PassThru
    Set-Content -LiteralPath (Join-Path $pidDirectory "namesrv.pid") -Value $nameServerProcess.Id
    if (-not (Wait-TcpPort -TargetHost "127.0.0.1" -Port 9876 -TimeoutSeconds 20)) {
        throw "RocketMQ NameServer did not start. Check $RuntimeHome\logs\rocketmqlogs."
    }
    Write-Host "RocketMQ NameServer started: 127.0.0.1:9876"
} else {
    Write-Host "RocketMQ NameServer already listening: 127.0.0.1:9876"
}

if (-not (Test-TcpPort -TargetHost "127.0.0.1" -Port 10911)) {
    $brokerProcess = Start-Process `
        -FilePath $brokerCmd `
        -ArgumentList @("-c", $brokerConfig) `
        -WorkingDirectory $RocketMqHome `
        -WindowStyle Hidden `
        -PassThru
    Set-Content -LiteralPath (Join-Path $pidDirectory "broker.pid") -Value $brokerProcess.Id
    if (-not (Wait-TcpPort -TargetHost "127.0.0.1" -Port 10911 -TimeoutSeconds 30)) {
        throw "RocketMQ Broker did not start. Check $RuntimeHome\logs\rocketmqlogs."
    }
    Write-Host "RocketMQ Broker started: 127.0.0.1:10911"
} else {
    Write-Host "RocketMQ Broker already listening: 127.0.0.1:10911"
}

& $adminCmd updateTopic -n "127.0.0.1:9876" -c "DefaultCluster" -t "short-link-stats"
if ($LASTEXITCODE -ne 0) {
    throw "Failed to create or update RocketMQ topic: short-link-stats"
}

& $adminCmd updateSubGroup -n "127.0.0.1:9876" -c "DefaultCluster" -g "short-link-stats-consumer"
if ($LASTEXITCODE -ne 0) {
    throw "Failed to create or update RocketMQ consumer group: short-link-stats-consumer"
}

Write-Host "RocketMQ home: $RocketMqHome"
Write-Host "RocketMQ runtime: $RuntimeHome"
