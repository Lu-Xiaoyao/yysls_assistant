# 在项目根目录执行: .\build.ps1
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$py = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $py)) {
    Write-Host "未找到 .venv，使用系统 python"
    $py = "python"
}

& $py -m pip install -q pyinstaller pynput
& $py -m PyInstaller `
    --onefile `
    --windowed `
    --name "yysls_assistant" `
    keyboard_spammer.py

Write-Host "输出目录: $PSScriptRoot\dist\"
