# Windows PowerShell içinde kaynak klasöründen çalıştırın.
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
python -m PyInstaller -y --onefile --windowed --name trkontrol --collect-data zemberek --collect-data wordfreq --collect-data langcodes --copy-metadata wordfreq --hidden-import pkg_resources --paths . masaustu.py
if ($LASTEXITCODE -ne 0) { throw "Paket hazırlanamadı" }
$test = Start-Process -FilePath .\dist\trkontrol.exe -ArgumentList '--oz-test' -WindowStyle Hidden -Wait -PassThru
if ($test.ExitCode -ne 0) { throw "Paket testi başarısız. oz-test.log dosyasını inceleyin." }
Get-FileHash .\dist\trkontrol.exe
