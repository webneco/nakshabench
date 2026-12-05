$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent "$PSScriptRoot"
Push-Location -LiteralPath "$ProjectRoot"
try {
    & "py" -3 -m venv ".venv"
    if ($LASTEXITCODE -ne 0) { throw "Virtual environment creation failed." }
    $Python = Join-Path "$ProjectRoot" ".venv\Scripts\python.exe"
    & "$Python" -m pip install -r "requirements.txt"
    if ($LASTEXITCODE -ne 0) { throw "Dependency installation failed." }
    & "$Python" -m pip install -e "."
    if ($LASTEXITCODE -ne 0) { throw "Package installation failed." }
    $Bench = Join-Path "$ProjectRoot" ".venv\Scripts\nakshabench.exe"
    & "$Bench" all @args
    if ($LASTEXITCODE -ne 0) { throw "Benchmark failed." }
}
finally {
    Pop-Location
}
