$ErrorActionPreference = "Stop"

$RepoRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
$PythonExe = "E:\NewApplication\CodeToRun\condaEnv\llm-pytorch310\python.exe"
$EnvName = "llm-pytorch310"

if (!(Test-Path $PythonExe)) {
    throw "Required Python not found: $PythonExe"
}

Set-Location $RepoRoot

$env:REQUIRED_CONDA_ENV = $EnvName
$env:REQUIRED_PYTHON_EXE = $PythonExe
$env:ENFORCE_RUNTIME_ENV = "1"

$PreviousErrorActionPreference = $ErrorActionPreference
$ErrorActionPreference = "Continue"
& $PythonExe -c "import fastapi, uvicorn" *> $null
$DependencyCheckExitCode = $LASTEXITCODE
$ErrorActionPreference = $PreviousErrorActionPreference

if ($DependencyCheckExitCode -ne 0) {
    throw "Required web dependencies are missing in $EnvName. Install with: $PythonExe -m pip install -r requirements.txt uvicorn"
}

& $PythonExe -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
