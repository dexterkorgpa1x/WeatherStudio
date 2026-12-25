
$ErrorActionPreference = "Stop"

$Project = "C:\Users\dexte\OneDrive\Desktop\WeatherStudio"
$RepoName = "WeatherStudio"

Set-Location $Project

# Adaugam Git in PATH daca este instalat in locatia standard
if (Test-Path "C:\Program Files\Git\cmd\git.exe") {
    $env:Path += ";C:\Program Files\Git\cmd"
}

Write-Host "VERIFIC INSTALARILE..." -ForegroundColor Cyan

if (!(Get-Command git -ErrorAction SilentlyContinue)) {
    throw "Git nu este disponibil."
}

if (!(Get-Command gh -ErrorAction SilentlyContinue)) {
    throw "GitHub CLI nu este disponibil."
}

Write-Host "VERIFIC AUTENTIFICAREA GITHUB..." -ForegroundColor Cyan
gh auth status

if ($LASTEXITCODE -ne 0) {
    throw "Nu sunteti conectat la GitHub."
}

if (!(Test-Path ".\WeatherStudio.py")) {
    throw "Nu gasesc WeatherStudio.py in folder."
}

Write-Host ""
Write-Host "VERIFIC FISIERELE..." -ForegroundColor Cyan

$files = Get-ChildItem -Recurse -File |
    Where-Object {
        $_.FullName -notmatch '\\(\.git|dist|build|__pycache__|\.venv|venv)\\'
    }

$secretFound = $false

$pattern = '(?i)(password|passwd|api[_-]?key|access[_-]?token)\s*[:=]\s*["'']([^"'']{6,})["'']'

$allowedValues = @(
    "INTRODUCETI_PAROLA_WIFI",
    "PAROLA_WIFI",
    "YOUR_PASSWORD",
    "CHANGE_ME",
    "ASCUNS"
)

foreach ($file in $files) {
    if ($file.Extension -in @(".py", ".ino", ".cpp", ".h", ".txt", ".json")) {

        $content = Get-Content $file.FullName -Raw -ErrorAction SilentlyContinue
        $matchesFound = [regex]::Matches($content, $pattern)

        foreach ($match in $matchesFound) {
            $value = $match.Groups[2].Value

            if ($value -notin $allowedValues) {
                Write-Host "ATENTIE: Posibila parola sau cheie in $($file.FullName)" -ForegroundColor Red
                $secretFound = $true
            }
        }
    }
}

if ($secretFound) {
    Write-Host ""
    Write-Host "PUBLICAREA S-A OPRIT." -ForegroundColor Red
    Write-Host "Verificati fisierele indicate."
    Read-Host "Apasa Enter"
    exit
}

@'
__pycache__/
*.pyc
build/
*.spec
.venv/
venv/
.env
*.log
dist/
profiles/
*.local.json
.DS_Store
Thumbs.db
'@ | Set-Content ".gitignore" -Encoding UTF8

if (!(Test-Path ".\README.md")) {
@'
# Weather Studio

Windows application for monitoring and configuring an ESP32 weather station.

## Features
- Weather and air quality information
- ESP32 communication over Wi-Fi
- Display configuration
- Color and position customization

## Run
```powershell
py .\WeatherStudio.py
```

Configure your own Wi-Fi credentials locally before uploading the Arduino sketch.
'@ | Set-Content ".\README.md" -Encoding UTF8
}

if (!(Test-Path ".git")) {
    git init
    if ($LASTEXITCODE -ne 0) {
        throw "git init a esuat."
    }
}

git branch -M main

git add .

Write-Host ""
Write-Host "FISIERE PREGATITE PENTRU PUBLICARE:" -ForegroundColor Cyan
git status --short

Write-Host ""
Write-Host "VERIFICATI FISIERELE DE MAI SUS."
Write-Host "Nu continuati daca exista parole sau date private."

Read-Host "Daca lista este sigura, apasati Enter pentru continuare"

git diff --cached --quiet

if ($LASTEXITCODE -ne 0) {
    git commit -m "Initial public release of Weather Studio"

    if ($LASTEXITCODE -ne 0) {
        throw "Commit-ul a esuat."
    }
}

Write-Host ""
Write-Host "CREEZ REPOSITORY PUBLIC..." -ForegroundColor Cyan

gh repo create $RepoName --public --source=. --remote=origin --push

if ($LASTEXITCODE -ne 0) {
    throw "Publicarea a esuat. Verificati daca repository-ul exista deja."
}

Write-Host ""
Write-Host "WEATHER STUDIO A FOST PUBLICAT!" -ForegroundColor Green

gh repo view --web

Read-Host "Apasa Enter pentru inchidere"
