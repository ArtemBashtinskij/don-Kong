$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
python -m PyInstaller --noconfirm --clean --onefile --windowed --name DonKong `
    --collect-submodules views --add-data "sprites:sprites" --add-data "fonts:fonts" `
    --add-data "sounds:sounds" --add-data "game_config.ini:." main.py
if ($LASTEXITCODE -ne 0) { throw 'PyInstaller failed' }
$env:SDL_VIDEODRIVER = 'dummy'
$env:SDL_AUDIODRIVER = 'dummy'
$game = Start-Process -FilePath "$PSScriptRoot/dist/DonKong.exe" -ArgumentList '--smoke-test' -PassThru
if (-not $game.WaitForExit(60000)) { $game.Kill(); throw 'Startup timed out' }
if ($game.ExitCode -ne 0) { throw 'Game startup failed' }
