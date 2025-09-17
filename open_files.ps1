# مسیر پوشه پروژه
$projectPath = "C:\Users\Raman\Documents\MyBot"

# لیست فایل‌های پروژه
$files = @(
    "utils.py",
    "app.py",
    "config.py",
    "fetcher.py",
    "validator.py",
    "engine.py",
    "persistence.py",
    "telegram_notify.py",
    "tests/test_validator.py",
    "tests/test_fetcher.py",
    ".github/workflows/ci-cd.yml"
)

# حلقه برای باز کردن و نمایش هر فایل
foreach ($file in $files) {
    $filePath = Join-Path -Path $projectPath -ChildPath $file

    # بررسی وجود فایل
    if (Test-Path -Path $filePath) {
        Write-Host "Opening file: $file" -ForegroundColor Green

        # خواندن و نمایش محتوا
        $content = Get-Content -Path $filePath -Raw
        Write-Host "Content of $file :" -ForegroundColor Yellow
        Write-Host $content
        Write-Host "-----------------------------------" -ForegroundColor Cyan

        Write-Host "Press any key to continue to the next file..." -ForegroundColor Magenta
        $null = [Console]::ReadKey($true)
    } else {
        Write-Host "File not found: $file" -ForegroundColor Red
    }
}

Write-Host "All files processed!" -ForegroundColor Green