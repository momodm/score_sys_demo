param(
    [int]$BackendPort = 8000,
    [int]$FrontendPort = 5173,
    [int]$PostgresPort = 5432,
    [switch]$SkipPostgres,
    [switch]$SkipInstall,
    [switch]$OpenBrowser
)

$ErrorActionPreference = "Stop"

function Write-Step {
    param([string]$Message)
    Write-Host ""
    Write-Host "==> $Message" -ForegroundColor Cyan
}

function Get-Listener {
    param([int]$Port)
    Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue |
        Select-Object -First 1
}

function Wait-Port {
    param(
        [int]$Port,
        [int]$TimeoutSeconds = 30
    )
    for ($i = 0; $i -lt $TimeoutSeconds; $i++) {
        if (Get-Listener -Port $Port) {
            return $true
        }
        Start-Sleep -Seconds 1
    }
    return $false
}

function Show-PortOwner {
    param([int]$Port)
    $listener = Get-Listener -Port $Port
    if (-not $listener) {
        return
    }
    $process = Get-Process -Id $listener.OwningProcess -ErrorAction SilentlyContinue
    if ($process) {
        Write-Host "Port $Port is already listening: PID $($process.Id) $($process.ProcessName)"
    } else {
        Write-Host "Port $Port is already listening: PID $($listener.OwningProcess)"
    }
}

function Get-PortProcess {
    param([int]$Port)
    $listener = Get-Listener -Port $Port
    if (-not $listener) {
        return $null
    }
    Get-CimInstance Win32_Process -Filter "ProcessId=$($listener.OwningProcess)" -ErrorAction SilentlyContinue
}

function Assert-PortOwner {
    param(
        [int]$Port,
        [string]$ExpectedPath,
        [string]$Label
    )
    $process = Get-PortProcess -Port $Port
    if (-not $process) {
        return
    }
    $commandLine = [string]$process.CommandLine
    $normalizedCommand = $commandLine.ToLowerInvariant()
    $normalizedPath = $ExpectedPath.ToLowerInvariant()
    if (-not $normalizedCommand.Contains($normalizedPath)) {
        throw "$Label port $Port is occupied by another process. PID $($process.ProcessId): $commandLine`nClose that process first, or run scripts\stop_dev.ps1 -Ports $Port."
    }
}

function Assert-BackendApi {
    param([int]$Port)
    try {
        $response = Invoke-WebRequest -Uri "http://127.0.0.1:$Port/api/openapi.json" -UseBasicParsing -TimeoutSec 5
        if ($response.Content -notmatch "scoring_api_login") {
            throw "OpenAPI title mismatch."
        }
    } catch {
        $process = Get-PortProcess -Port $Port
        $detail = if ($process) { " PID $($process.ProcessId): $($process.CommandLine)" } else { "" }
        throw "Backend port $Port is occupied, but it does not look like the scoring system API.$detail`nClose that process first, or run scripts\stop_dev.ps1 -Ports $Port."
    }
}

$RepoRoot = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot "..")).Path
$FrontendRoot = Join-Path $RepoRoot "frontend\xinpingfen"
$LogDir = Join-Path $RepoRoot "logs"
$BackendPython = Join-Path $RepoRoot ".venv\Scripts\python.exe"
$BackendManage = Join-Path $RepoRoot "manage.py"
$PostgresStart = "D:\PostgreSQL\9.2.4\start-postgresql-9.2.4.cmd"
$BackendUrl = "http://127.0.0.1:$BackendPort"
$FrontendUrl = "http://127.0.0.1:$FrontendPort"

New-Item -ItemType Directory -Force -Path $LogDir | Out-Null

Write-Host "Score system local launcher"
Write-Host "Backend : $RepoRoot"
Write-Host "Frontend: $FrontendRoot"
Write-Host "Logs    : $LogDir"

if (-not (Test-Path -LiteralPath $BackendPython)) {
    throw "Backend Python not found: $BackendPython. Create the venv and install requirements first."
}
if (-not (Test-Path -LiteralPath $FrontendRoot)) {
    throw "Frontend project not found: $FrontendRoot"
}

if (-not $SkipPostgres) {
    Write-Step "Checking PostgreSQL"
    if (Get-Listener -Port $PostgresPort) {
        Show-PortOwner -Port $PostgresPort
    } elseif (Test-Path -LiteralPath $PostgresStart) {
        Write-Host "Starting local PostgreSQL 9.2.4..."
        $postgresStarter = Start-Process `
            -FilePath "cmd.exe" `
            -ArgumentList @("/c", "`"$PostgresStart`"") `
            -WindowStyle Hidden `
            -PassThru
        if (-not (Wait-Port -Port $PostgresPort -TimeoutSeconds 30)) {
            if (-not $postgresStarter.HasExited) {
                Stop-Process -Id $postgresStarter.Id -Force -ErrorAction SilentlyContinue
            }
            throw "PostgreSQL did not start on port $PostgresPort. Check D:\PostgreSQL\9.2.4\postgresql.log."
        }
        if (-not $postgresStarter.WaitForExit(3000)) {
            Stop-Process -Id $postgresStarter.Id -Force -ErrorAction SilentlyContinue
        }
    } else {
        throw "PostgreSQL is not listening on port $PostgresPort, and start script was not found: $PostgresStart"
    }
}

if (-not $SkipInstall) {
    Write-Step "Checking frontend dependencies"
    $NodeModules = Join-Path $FrontendRoot "node_modules"
    if (-not (Test-Path -LiteralPath $NodeModules)) {
        Write-Host "node_modules not found. Running npm install..."
        $install = Start-Process -FilePath "npm.cmd" -ArgumentList @("install") -WorkingDirectory $FrontendRoot -Wait -PassThru -NoNewWindow
        if ($install.ExitCode -ne 0) {
            throw "npm install failed with exit code $($install.ExitCode)"
        }
    } else {
        Write-Host "node_modules already exists."
    }
}

Write-Step "Starting backend"
if (Get-Listener -Port $BackendPort) {
    Assert-BackendApi -Port $BackendPort
    Show-PortOwner -Port $BackendPort
} else {
    $backendOut = Join-Path $LogDir "dev_backend.out.log"
    $backendErr = Join-Path $LogDir "dev_backend.err.log"
    $backendProcess = Start-Process `
        -FilePath $BackendPython `
        -ArgumentList @($BackendManage, "runserver", "127.0.0.1:$BackendPort") `
        -WorkingDirectory $RepoRoot `
        -WindowStyle Hidden `
        -RedirectStandardOutput $backendOut `
        -RedirectStandardError $backendErr `
        -PassThru
    Write-Host "Backend started: PID $($backendProcess.Id)"
    if (-not (Wait-Port -Port $BackendPort -TimeoutSeconds 30)) {
        throw "Backend did not start on port $BackendPort. Check $backendErr"
    }
}

Write-Step "Starting frontend"
if (Get-Listener -Port $FrontendPort) {
    Assert-PortOwner -Port $FrontendPort -ExpectedPath $FrontendRoot -Label "Frontend"
    Show-PortOwner -Port $FrontendPort
} else {
    $frontendOut = Join-Path $LogDir "dev_frontend.out.log"
    $frontendErr = Join-Path $LogDir "dev_frontend.err.log"
    $frontendProcess = Start-Process `
        -FilePath "npm.cmd" `
        -ArgumentList @("run", "dev", "--", "--host", "127.0.0.1", "--port", "$FrontendPort") `
        -WorkingDirectory $FrontendRoot `
        -WindowStyle Hidden `
        -RedirectStandardOutput $frontendOut `
        -RedirectStandardError $frontendErr `
        -PassThru
    Write-Host "Frontend started: PID $($frontendProcess.Id)"
    if (-not (Wait-Port -Port $FrontendPort -TimeoutSeconds 45)) {
        throw "Frontend did not start on port $FrontendPort. Check $frontendErr"
    }
}

Write-Step "Ready"
Write-Host "Backend API : $BackendUrl/api/docs"
Write-Host "Frontend    : $FrontendUrl/"
Write-Host "Stop script : $RepoRoot\scripts\stop_dev.ps1"

if ($OpenBrowser) {
    Start-Process $FrontendUrl
}
