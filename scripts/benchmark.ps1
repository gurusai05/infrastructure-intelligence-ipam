param(
    [string]$Container = "ipam-api-v4"
)

$ErrorActionPreference = "Stop"

$Network = "01-infrastructure-intelligence-ipam_default"
$Endpoint = "http://${Container}:8000/api/v1/summary"
$Timestamp = Get-Date -Format "yyyyMMdd-HHmmss"
$Root = Split-Path -Parent $PSScriptRoot
$Evidence = Join-Path $Root "evidence\$Container-$Timestamp"

New-Item -ItemType Directory -Path $Evidence -Force | Out-Null

$Workloads = @(
    @{ Requests = 500; Concurrency = 20 }
    @{ Requests = 2000; Concurrency = 50 }
    @{ Requests = 5000; Concurrency = 100 }
    @{ Requests = 50000; Concurrency = 100 }
)

foreach ($Test in $Workloads) {

    $N = $Test.Requests
    $C = $Test.Concurrency

    $File = Join-Path $Evidence "requests-$N-concurrency-$C.txt"

    Write-Host ""
    Write-Host "===================================="
    Write-Host "Container: $Container"
    Write-Host "Requests: $N"
    Write-Host "Concurrency: $C"
    Write-Host "===================================="

    docker run --rm --network $Network httpd:2.4-alpine ab -n $N -c $C $Endpoint |
        Tee-Object -FilePath $File

    if ($LASTEXITCODE -ne 0) {
        throw "Benchmark command failed: $N requests"
    }

    Start-Sleep -Seconds 5
}

Write-Host ""
Write-Host "All benchmark commands completed."
Write-Host "Results saved to: $Evidence"
