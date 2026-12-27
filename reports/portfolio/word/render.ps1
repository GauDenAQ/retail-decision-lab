# Export the document read-only using a dedicated Word instance on Windows.
param([switch]$Draft)
$ErrorActionPreference = 'Stop'
$outDir = Join-Path $PSScriptRoot '.qa'
[void][IO.Directory]::CreateDirectory($outDir)
$base = if ($Draft) { $outDir } else { $PSScriptRoot }
$stem = if ($Draft) { 'draft' } else { 'final' }
$path = (Resolve-Path -LiteralPath (Join-Path $base 'Portfolio_Review.docx')).Path
$target = Join-Path $outDir "$stem.pdf"
$sha = (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash
$app = $null
$document = $null
$own = $false
try {
    $app = New-Object -ComObject Word.Application
    if ($app.Documents.Count -ne 0) { throw "A separate Word instance is required." }
    $own = $true
    $app.Visible = $false
    $app.DisplayAlerts = 0
    $app.AutomationSecurity = 3
    $document = $app.Documents.Open($path, $false, $true, $false)
    $document.Repaginate()
    $pages = $document.ComputeStatistics(2)
    $document.ExportAsFixedFormat($target,17)
    Write-Output "Word $($app.Version), $pages pages, $($document.Tables.Count) tables, $($document.InlineShapes.Count) charts, $($document.Hyperlinks.Count) links."
    if (-not $Draft -and $pages -ne 8) { throw "Check printed page count." }
} finally {
    if ($document) {
        $document.Close(0)
        [void][Runtime.InteropServices.Marshal]::FinalReleaseComObject($document)
    }
    if ($app) {
        if ($own -and $app.Documents.Count -eq 0) { $app.Quit(0) }
        [void][Runtime.InteropServices.Marshal]::FinalReleaseComObject($app)
    }
}
if ((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash -ne $sha) {
    throw 'Unexpected document change'
}
[IO.File]::WriteAllText((Join-Path $outDir "$stem.sha256"), $sha.ToLowerInvariant())
