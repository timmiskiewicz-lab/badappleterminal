param([string]$Prefix = "")
$ErrorActionPreference = "Stop"
$pythonCommand = if (Get-Command py -ErrorAction SilentlyContinue) { "py" } else { "python" }
$pythonArguments = if ($pythonCommand -eq "py") { @("-3") } else { @() }
$scriptArguments = @((Join-Path $PSScriptRoot "scripts/install.py"))
if ($Prefix) { $scriptArguments += @("--prefix", $Prefix) }
& $pythonCommand @pythonArguments @scriptArguments
if ($LASTEXITCODE -ne 0) { throw "Instalacja nie powiodla sie." }
$target = if ($Prefix) { [IO.Path]::GetFullPath($Prefix) } else { Join-Path $env:LOCALAPPDATA "BadAppleTerminal" }
$env:Path = (Join-Path $target "bin") + ";" + $env:Path
Write-Host "Gotowe. Wpisz: badapple"
