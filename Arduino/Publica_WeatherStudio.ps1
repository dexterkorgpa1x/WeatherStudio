
$ErrorActionPreference = "Stop"

$Project = "C:\Users\dexte\OneDrive\Desktop\WeatherStudio"
$RepoName = "WeatherStudio"

Write-Host ""
Write-Host "======================================" -ForegroundColor Cyan
Write-Host "       WEATHER STUDIO - GITHUB"
Write-Host "======================================" -ForegroundColor Cyan
Write-Host ""

# Verificare folder
if (!(Test-Path $Project)) {
    Write-Host "EROARE: Folderul proiectului nu exista!" -ForegroundColor Red
    Read-Host "Apasati Enter"
    exit
}

Set-Location $Project

# Verificare Git
if (!(Get-Command git -ErrorAction SilentlyContinue)) {
    Write-Host "Git nu este instalat sau nu este in PATH." -ForegroundColor Red
    Read-Host "Apasati Enter"
    exit
}

# Verificare GitHub CLI
if (!(Get-Command gh -ErrorAction SilentlyContinue)) {
    Write-Host "Lipseste GitHub CLI (gh)." -ForegroundColor Yellow
    Write-Host "Instalati-l cu aceasta comanda:"
    Write-Host "winget install --id GitHub.cli"
    Read-Host "Apasati Enter"
    exit
}

# Verificare autentificare GitHub
Write-Host "Verific autentificarea GitHub..." -ForegroundColor Cyan

gh auth status
if ($LASTEXITCODE -ne 0) {
    Write-Host ""
    Write-Host "Trebuie sa va conectati la GitHub." -ForegroundColor Yellow
    gh auth login
    if ($LASTEXITCODE -ne 0) {
        throw "Autentificarea GitHub a esuat."
    }
}

# Verificare fisiere proiect
if (!(Test-Path ".\WeatherStudio.py")) {
    throw "Nu gasesc WeatherStudio.py in folderul proiectului."
}

# Verificare parole in fisierele sursa
Write-Host ""
Write-Host "Verific fisierele pentru parole..." -ForegroundColor Cyan

$sourceFiles = Get-ChildItem -Recurse -File |
    Where-Object {
        $_.FullName -notmatch '\\(\.git|dist|build|__pycache__|\.venv|venv)\\' -and
        $_.Extension -in @(".py", ".ino", ".cpp", ".h", ".txt")
    }

$secretFound = $false

foreach ($file in $sourceFiles) {
    $lines = Get-Content $file.FullName

    foreach ($line in $lines) {
        if ($line -match 'password\s*=\s*["'']([^"'']+)["'']') {
            $value = $Matches[1]

            if ($value -notmatch '^(INTRODUCETI_PAROLA_WIFI|PAROLA_WIFI|YOUR_PASSWORD|CHANGE_ME)$') {
                Write-Host "Posibila parola gasita in: $($file.Name)" -ForegroundColor Red
                $secretFound = $true
            }
        }

        if ($line -match '(api[_-]?key|access[_-]?token)\s*=\s*["''][^"'']{8,}["'']') {
            Write-Host "Posibila cheie secreta in: $($file.Name)" -ForegroundColor Red
            $secretFound = $true
        }
    }
}

if ($secretFound) {
    Write-Host ""
    Write-Host "PUBLICAREA A FOST OPRITA." -ForegroundColor Red
    Write-Host "Inlocuiti parolele si cheile reale cu valori fictive."
    Read-Host "Apasati Enter"
    exit
}

# Creare .gitignore
$gitignore = @'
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
'@

Set-Content -Path ".gitignore" -Value $gitignore -Encoding UTF8

# Creare README daca nu exista
if (!(Test-Path ".\README.md")) {
    $readme = @'
# Weather Studio

Weather Studio is a Windows application for monitoring and configuring an ESP32 weather station.

## Features

- Weather and air quality information
- ESP32 communication over Wi-Fi
- Display configuration
- Color and position customization
- Windows desktop application

## Requirements

- Windows 10 or Windows 11
- ESP32 weather station
- Python (only if running from source)

## Run from Python

```powershell
py .\WeatherStudio.py
```

## Arduino

Upload the Arduino sketch to your compatible ESP32 board.

Configure your own Wi-Fi credentials locally before uploading.

## License

MIT
'@

    Set-Content -Path ".\README.md" -Value $readme -Encoding UTF8
}

# Initializare Git
if (!(Test-Path ".git")) {
    git init
    if ($LASTEXITCODE -ne 0) { throw "git init a esuat." }
}

# Configurare branch
git branch -M main

# Adaugare fisiere
git add .
if ($LASTEXITCODE -ne 0) { throw "git add a esuat." }

# Verificare lista
Write-Host ""
Write-Host "Fisiere pregatite pentru publicare:" -ForegroundColor Cyan
git status --short

# Commit
git diff --cached --quiet
if ($LASTEXITCODE -eq 0) {
    Write-Host "Nu exista modificari noi de salvat."
} else {
    git commit -m "Initial public release of Weather Studio"
    if ($LASTEXITCODE -ne 0) { throw "Commit-ul a esuat." }
}

# Creare repository public si incarcare
Write-Host ""
Write-Host "Creez repository PUBLIC si incarc proiectul..." -ForegroundColor Cyan

gh repo create $RepoName --public --source=. --remote=origin --push

if ($LASTEXITCODE -ne 0) {
    throw "Crearea repository-ului sau incarcarea a esuat. Verificati daca repository-ul exista deja."
}

Write-Host ""
Write-Host "======================================" -ForegroundColor Green
Write-Host " WEATHER STUDIO A FOST PUBLICAT!" -ForegroundColor Green
Write-Host "======================================" -ForegroundColor Green

gh repo view --web

Read-Host "Apasati Enter pentru inchidere"
