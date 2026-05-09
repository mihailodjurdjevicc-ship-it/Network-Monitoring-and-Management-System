# Database Setup Script for NMMS
# This script will help you set up the MySQL database

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "NMMS Database Setup Script" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Find MySQL executable
$mysqlPath = (Get-ChildItem "C:\Program Files\MySQL" -Recurse -Filter "mysql.exe" -ErrorAction SilentlyContinue | Select-Object -First 1).FullName

if (-not $mysqlPath) {
    $mysqlPath = (Get-ChildItem "C:\Program Files (x86)\MySQL" -Recurse -Filter "mysql.exe" -ErrorAction SilentlyContinue | Select-Object -First 1).FullName
}

if (-not $mysqlPath) {
    Write-Host "[ERROR] MySQL executable not found!" -ForegroundColor Red
    Write-Host "Please ensure MySQL is installed and add it to your PATH" -ForegroundColor Yellow
    exit 1
}

Write-Host "[OK] Found MySQL at: $mysqlPath" -ForegroundColor Green
Write-Host ""

# Prompt for MySQL root password
$rootPassword = Read-Host "Enter MySQL root password (press Enter if no password)"

# Create SQL setup script
$setupSQL = @"
CREATE DATABASE IF NOT EXISTS nmms_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE USER IF NOT EXISTS 'nmms_user'@'localhost' IDENTIFIED BY 'nmms_password_123';
GRANT ALL PRIVILEGES ON nmms_db.* TO 'nmms_user'@'localhost';
FLUSH PRIVILEGES;

USE nmms_db;
"@

# Save SQL to temp file
$tempSQL = "$env:TEMP\nmms_setup.sql"
$setupSQL | Out-File -FilePath $tempSQL -Encoding UTF8

Write-Host "Creating database and user..." -ForegroundColor Yellow

# Run SQL commands
if ($rootPassword) {
    $result = & $mysqlPath -u root -p"$rootPassword" -e $setupSQL 2>&1
} else {
    $result = & $mysqlPath -u root -e $setupSQL 2>&1
}

if ($LASTEXITCODE -eq 0) {
    Write-Host "[OK] Database and user created successfully!" -ForegroundColor Green
} else {
    Write-Host "[WARNING] There may have been an issue. Continuing anyway..." -ForegroundColor Yellow
    Write-Host "Output: $result" -ForegroundColor Gray
}

# Import schema
Write-Host ""
Write-Host "Importing database schema..." -ForegroundColor Yellow

$schemaFile = Join-Path $PSScriptRoot "database\schema.sql"

if (Test-Path $schemaFile) {
    if ($rootPassword) {
        Get-Content $schemaFile | & $mysqlPath -u root -p"$rootPassword" nmms_db 2>&1
    } else {
        Get-Content $schemaFile | & $mysqlPath -u root nmms_db 2>&1
    }
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host "[OK] Schema imported successfully!" -ForegroundColor Green
    } else {
        Write-Host "[ERROR] Schema import failed. You may need to run manually:" -ForegroundColor Red
        Write-Host "Get-Content database\schema.sql | mysql -u root -p nmms_db" -ForegroundColor Yellow
    }
} else {
    Write-Host "[ERROR] Schema file not found: $schemaFile" -ForegroundColor Red
}

# Clean up
Remove-Item $tempSQL -ErrorAction SilentlyContinue

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Database setup complete!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "IMPORTANT: Update config\.env with:" -ForegroundColor Yellow
Write-Host "  DB_PASSWORD=nmms_password_123" -ForegroundColor Yellow
Write-Host ""
Write-Host "Or change the password in MySQL and update .env accordingly." -ForegroundColor Yellow

