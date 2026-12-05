$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent "$PSScriptRoot"
Push-Location -LiteralPath "$ProjectRoot"
try {
    & "py" -3.12 -m venv ".venv312"
    if ($LASTEXITCODE -ne 0) { throw "Install Python 3.12 (64-bit), then rerun this script." }
    $Python = Join-Path "$ProjectRoot" ".venv312\Scripts\python.exe"
    & "$Python" -m pip install --only-binary=:all: -r "requirements.txt"
    if ($LASTEXITCODE -ne 0) { throw "Wheel installation failed. Check the pip error above." }
    & "$Python" -m pip install --no-deps -e "."
    if ($LASTEXITCODE -ne 0) { throw "Package installation failed." }
    $Bench = Join-Path "$ProjectRoot" ".venv312\Scripts\nakshabench.exe"
    & "$Bench" all @args
    if ($LASTEXITCODE -ne 0) { throw "Benchmark failed." }
}
finally {
    Pop-Location
}
