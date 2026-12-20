param(
    [string]$Container = "ipam-api-v4"
)

$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot

$Latest = Get-ChildItem (Join-Path $Root "evidence") -Directory |
    Where-Object { $_.Name -like "$Container-*" } |
    Sort-Object Name -Descending |
    Select-Object -First 1

if (-not $Latest) {
    throw "No benchmark evidence found."
}

$File = Join-Path $Latest.FullName "requests-50000-concurrency-100.txt"
$Content = Get-Content $File -Raw

function Read-Metric {
    param([string]$Pattern)

    if ($Content -match $Pattern) {
        return [double]$Matches[1]
    }

    throw "Required metric missing: $Pattern"
}

$Completed = Read-Metric 'Complete requests:\s+(\d+)'
$Failed = Read-Metric 'Failed requests:\s+(\d+)'
$RPS = Read-Metric 'Requests per second:\s+([\d.]+)'
$P95 = Read-Metric '(?m)^\s*95%\s+(\d+)'
$P99 = Read-Metric '(?m)^\s*99%\s+(\d+)'

$Non2xx = 0

if ($Content -match 'Non-2xx responses:\s+(\d+)') {
    $Non2xx = [int]$Matches[1]
}

$Checks = @(
    @{ Metric = "Completed requests"; Actual = $Completed; Target = "50000"; Pass = ($Completed -eq 50000) }
    @{ Metric = "Failed requests"; Actual = $Failed; Target = "0"; Pass = ($Failed -eq 0) }
    @{ Metric = "Non-2xx responses"; Actual = $Non2xx; Target = "0"; Pass = ($Non2xx -eq 0) }
    @{ Metric = "Throughput"; Actual = $RPS; Target = ">= 900 RPS"; Pass = ($RPS -ge 900) }
    @{ Metric = "P95 latency"; Actual = $P95; Target = "<= 250 ms"; Pass = ($P95 -le 250) }
    @{ Metric = "P99 latency"; Actual = $P99; Target = "<= 400 ms"; Pass = ($P99 -le 400) }
)

$AllPassed = $true

Write-Host "`nPERFORMANCE QUALITY GATE"
Write-Host "========================"

foreach ($Check in $Checks) {
    if ($Check.Pass) {
        Write-Host "[PASS] $($Check.Metric): $($Check.Actual) | Target: $($Check.Target)" -ForegroundColor Green
    }
    else {
        Write-Host "[FAIL] $($Check.Metric): $($Check.Actual) | Target: $($Check.Target)" -ForegroundColor Red
        $AllPassed = $false
    }
}

if (-not $AllPassed) {
    Write-Host "`nQUALITY GATE FAILED" -ForegroundColor Red
    exit 1
}

Write-Host "`nQUALITY GATE PASSED" -ForegroundColor Green
exit 0
