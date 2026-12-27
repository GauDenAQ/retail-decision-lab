@echo off
setlocal DisableDelayedExpansion
cd /d "%~dp0" || exit /b 1
if exist ".local\win313\ready.txt" (
  if not exist ".local\win313\python.exe" goto damaged
  ".local\win313\python.exe" -B -X utf8 tools\windows\prepare.py --check-installed >nul
  if errorlevel 1 goto damaged
  echo Existing installation checked. Open Open_Lab.cmd.
  exit /b 0
)
if exist ".local\win313" goto damaged
set "RDL_SETUP_ROOT=%CD%"
echo Retail Decision Lab / Windows x64
echo Checking CPython and 14 wheels. Missing files come from Python.org and PyPI.
echo All files stay in the current project. No administrator rights needed.
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -NonInteractive -Command ^
  "$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue';" ^
  "if (-not [Environment]::Is64BitOperatingSystem){throw 'Windows x64 required'};" ^
  "$root=$env:RDL_SETUP_ROOT;Set-Location -LiteralPath $root;if((Get-Location).ProviderPath -ne $root){throw 'Unexpected project location'};" ^
  "$local=Join-Path $root '.local';$base=Join-Path $root '.cache';$cache=Join-Path $base 'windows-kit';" ^
  "foreach($dir in @($local,$base,$cache)){[IO.Directory]::CreateDirectory($dir)|Out-Null;if([IO.File]::GetAttributes($dir) -band [IO.FileAttributes]::ReparsePoint){throw 'Use a project with ordinary .local and .cache folders.'}};" ^
  "$dest=Join-Path $local 'win313';if(Test-Path -LiteralPath $dest){throw 'An earlier local installation exists. No files were replaced.'};" ^
  "$hash='9E35319BFFEDAB8B36AD44D8F377CB4F1733BCEC257A0B6D04D94F01486DDB38';" ^
  "function Test-RetailArchive($p){if(-not [IO.File]::Exists($p)){return $false};if([IO.File]::GetAttributes($p) -band [IO.FileAttributes]::ReparsePoint){return $false};$algo=[Security.Cryptography.SHA256]::Create();$stream=[IO.File]::OpenRead($p);try{return [BitConverter]::ToString($algo.ComputeHash($stream)).Replace('-','') -eq $hash}finally{$stream.Dispose();$algo.Dispose()}};" ^
  "$file=Join-Path $cache 'python-3.13.17-embed-amd64.zip';" ^
  "if(-not (Test-RetailArchive $file)){" ^
  "if(Test-Path -LiteralPath $file){Write-Host 'Preserving prior Python cache entry.';$file=Join-Path $cache ('python-'+[guid]::NewGuid().ToString('N')+'.zip')};" ^
  "$part=Join-Path $cache ([guid]::NewGuid().ToString('N')+'.partial');" ^
  "$response=Invoke-WebRequest -UseBasicParsing -TimeoutSec 100 -MaximumRedirection 0 -Uri 'https://www.python.org/ftp/python/3.13.17/python-3.13.17-embed-amd64.zip';" ^
  "$output=[IO.File]::Open($part,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write);try{$response.RawContentStream.Position=0;$response.RawContentStream.CopyTo($output)}finally{$output.Dispose();$response.RawContentStream.Dispose()};" ^
  "if(-not (Test-RetailArchive $part)){throw 'Python archive checksum mismatch. Retry Setup_Lab.cmd.'};" ^
  "[IO.File]::Move($part,$file)};" ^
  "if(-not (Test-RetailArchive $file)){throw 'Python archive checksum mismatch'};" ^
  "$stage=Join-Path $local ('setup-'+[guid]::NewGuid().ToString('N'));" ^
  "if(Test-Path -LiteralPath $stage){throw 'Unexpected setup folder'};" ^
  "Add-Type -AssemblyName System.IO.Compression.FileSystem;[IO.Compression.ZipFile]::ExtractToDirectory($file,$stage);" ^
  "& (Join-Path $stage 'python.exe') -B -X utf8 'tools\windows\prepare.py';if($LASTEXITCODE -ne 0){throw 'Setup failed. The original environment is unchanged.'};" ^
  "if(((Resolve-Path -LiteralPath $stage).ProviderPath -ne $stage) -or ([IO.Path]::GetDirectoryName($stage) -ne $local) -or ([IO.Path]::GetDirectoryName($dest) -ne $local) -or (Test-Path -LiteralPath $dest) -or -not [IO.File]::Exists((Join-Path $stage 'ready.txt'))){throw 'Unexpected installation directory'};" ^
  "[IO.Directory]::Move($stage,$dest);Write-Host 'Ready. Double-click Open_Lab.cmd.'"
if errorlevel 1 (
  echo Setup did not complete. See tools\windows\README.md.
  if /i not "%~1"=="--quiet" pause
  exit /b 1
)
if /i not "%~1"=="--quiet" pause
exit /b 0

:damaged
echo Local installation incomplete or incompatible. No files were replaced.
echo Close the lab. Rename .local\win313 to a new backup name, then retry Setup_Lab.cmd.
echo See tools\windows\README.md for recovery.
if /i not "%~1"=="--quiet" pause
exit /b 1
