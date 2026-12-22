$ErrorActionPreference = "Stop"
$project = Split-Path -Parent $PSScriptRoot
Set-Location $project
$python = Join-Path $project ".venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $python)) {
    python -m venv .venv
}
& $python -m pip install -r requirements.txt
$apiJob = Start-Job -WorkingDirectory $project -ScriptBlock {
    & ".\.venv\Scripts\python.exe" -m uvicorn app.api:app --host 127.0.0.1 --port 8000
}
try {
    Write-Host "SehatSathi API: http://localhost:8000/docs"
    Write-Host "SehatSathi UI:  http://localhost:8501"
    & $python -m streamlit run app/ui.py --server.address 127.0.0.1 --server.port 8501
}
finally {
    Stop-Job $apiJob -ErrorAction SilentlyContinue
    Remove-Job $apiJob -Force -ErrorAction SilentlyContinue
}
