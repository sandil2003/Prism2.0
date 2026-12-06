param(
    [ValidateSet("smoke", "nominal", "upload", "stress", "soak", "pipeline")]
    [string]$Profile = "smoke",
    [string]$TargetHost = "http://localhost:8000"
)

$ErrorActionPreference = "Stop"
$RepoRoot = Resolve-Path (Join-Path $PSScriptRoot "..\..")
$PythonExe = Join-Path $RepoRoot ".venv\Scripts\python.exe"
$LocustExe = Join-Path $RepoRoot ".venv\Scripts\locust.exe"
$ReportsDir = Join-Path $PSScriptRoot "reports"
New-Item -ItemType Directory -Force -Path $ReportsDir | Out-Null

switch ($Profile) {
    "smoke" {
        & $LocustExe -f (Join-Path $PSScriptRoot "locustfile.py") --headless -u 10 -r 5 -t 20s --host $TargetHost --html (Join-Path $ReportsDir "smoke_report.html") --csv (Join-Path $ReportsDir "smoke")
    }
    "nominal" {
        & $LocustExe -f (Join-Path $PSScriptRoot "locustfile.py") --headless -u 50 -r 5 -t 5m --tags crud cached --host $TargetHost --html (Join-Path $ReportsDir "nominal_report.html") --csv (Join-Path $ReportsDir "nominal")
    }
    "upload" {
        $env:UPLOAD_SIZE_MB = "10"
        & $LocustExe -f (Join-Path $PSScriptRoot "locustfile.py") --headless -u 10 -r 2 -t 2m --tags upload --host $TargetHost --html (Join-Path $ReportsDir "upload_report.html") --csv (Join-Path $ReportsDir "upload")
    }
    "stress" {
        & $LocustExe -f (Join-Path $PSScriptRoot "locustfile.py") --headless -u 150 -r 10 -t 4m --host $TargetHost --html (Join-Path $ReportsDir "stress_report.html") --csv (Join-Path $ReportsDir "stress")
    }
    "soak" {
        & $LocustExe -f (Join-Path $PSScriptRoot "locustfile.py") --headless -u 30 -r 5 -t 30m --host $TargetHost --html (Join-Path $ReportsDir "soak_report.html") --csv (Join-Path $ReportsDir "soak")
    }
    "pipeline" {
        & $PythonExe (Join-Path $PSScriptRoot "pipeline_benchmark.py") --mode mock --iterations 3
    }
}

exit $LASTEXITCODE
