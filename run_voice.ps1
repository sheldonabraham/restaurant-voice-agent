# Starts the Bella's voice page at http://localhost:8000 (asks for your Groq key, hidden, never saved).
Set-Location -Path $PSScriptRoot
$venv = "C:\venvs\voice"
$py = "$venv\Scripts\python.exe"
if (-not (Test-Path $py)) {
    Write-Host "First run: creating a Python environment..." -ForegroundColor Cyan
    if (Get-Command python -ErrorAction SilentlyContinue) { python -m venv $venv }
    elseif (Get-Command py -ErrorAction SilentlyContinue) { py -m venv $venv }
    else { Write-Host "Python was not found." -ForegroundColor Red; Read-Host "Press Enter to close"; exit 1 }
}
Write-Host "Checking libraries..." -ForegroundColor Cyan
& $py -m pip install -q --disable-pip-version-check -r requirements.txt
if ($LASTEXITCODE -ne 0) { Write-Host "Library install failed. Tell Claude." -ForegroundColor Red; Read-Host "Press Enter to close"; exit 1 }
New-Item -ItemType Directory -Force -Path results | Out-Null
Write-Host ""
Write-Host "To paste your key, RIGHT-CLICK inside this window (Ctrl+V does not work)." -ForegroundColor Yellow
while ($true) {
    $secure = Read-Host "Paste your Groq API key and press Enter" -AsSecureString
    $bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
    $key = ([Runtime.InteropServices.Marshal]::PtrToStringAuto($bstr)).Trim()
    [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr)
    if ($key.StartsWith("gsk_") -and $key.Length -ge 40) { break }
    Write-Host ("That does not look like a Groq key (got " + $key.Length + " characters). Try again with right-click.") -ForegroundColor Red
}
$env:GROQ_API_KEY = $key
$key = $null
$env:PYTHONUNBUFFERED = "1"
Write-Host "Running the automatic tests first..." -ForegroundColor Cyan
& $py tests\test_tools.py | Select-Object -Last 1
Write-Host ""
Write-Host "Starting the voice page. Edge will open (it has the Italian voices); allow the microphone when asked." -ForegroundColor Green
Write-Host "Hold the button, speak, release. Close this window to stop." -ForegroundColor Green
try { Start-Process "msedge" "http://localhost:8000" -ErrorAction Stop } catch { Start-Process "http://localhost:8000" }
& $py -m uvicorn src.server:app --port 8000
