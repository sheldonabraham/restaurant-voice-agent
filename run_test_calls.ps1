# Plays the 32 scripted test calls and scores them (asks for your Groq key, hidden, never saved).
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
Write-Host "Playing the test calls. Free tier allows roughly 10-15 calls a day; finished calls are saved," -ForegroundColor Cyan
Write-Host "so if it stops at the daily limit, just run this again tomorrow." -ForegroundColor Cyan
& $py -m src.run_calls 2>&1 | ForEach-Object { "$_" } | Tee-Object -FilePath results\test_calls_log.txt -Append
$env:GROQ_API_KEY = $null
Write-Host ""
Write-Host "Done for now. Tell Claude." -ForegroundColor Green
Read-Host "Press Enter to close"
