# MySQL Query Helper Script
# Usage: .\mysql_query.ps1 "SELECT * FROM devices;"

param(
    [Parameter(Mandatory=$true)]
    [string]$Query
)

# Find MySQL executable
$mysqlPath = (Get-ChildItem "C:\Program Files\MySQL" -Recurse -Filter "mysql.exe" -ErrorAction SilentlyContinue | Select-Object -First 1).FullName

if (-not $mysqlPath) {
    $mysqlPath = (Get-ChildItem "C:\Program Files (x86)\MySQL" -Recurse -Filter "mysql.exe" -ErrorAction SilentlyContinue | Select-Object -First 1).FullName
}

if (-not $mysqlPath) {
    Write-Host "[ERROR] MySQL executable not found!" -ForegroundColor Red
    exit 1
}

# Run query
& $mysqlPath -u nmms_user -pnmms_password_123 nmms_db -e $Query

