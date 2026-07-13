param(
    [int[]]$Ports = @(8000, 5173),
    [switch]$IncludePostgres
)

$ErrorActionPreference = "Stop"

if ($IncludePostgres -and -not ($Ports -contains 5432)) {
    $Ports += 5432
}

foreach ($port in $Ports) {
    $connections = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue
    if (-not $connections) {
        Write-Host "Port $port is not listening."
        continue
    }
    foreach ($connection in $connections) {
        $process = Get-Process -Id $connection.OwningProcess -ErrorAction SilentlyContinue
        if (-not $process) {
            Write-Host "Port $port owner PID $($connection.OwningProcess) was not found."
            continue
        }
        Stop-Process -Id $process.Id -Force
        Write-Host "Stopped port $port process PID $($process.Id) $($process.ProcessName)."
    }
}
