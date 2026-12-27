# Render only the report, in a private Word instance. Keep visual checks out of the release.
param([switch]$Draft)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../..')).Path
$source = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot 'Adaptive_Review.docx')).Path
$qa = Join-Path $root '.cache/word3'
[void][IO.Directory]::CreateDirectory($qa)
$tag = if ($Draft) {'draft'} else {'final'}
$pdf = Join-Path $qa "$tag.pdf"
$word = $null
$doc = $null
$private = $false
try {
    $word = New-Object -ComObject Word.Application
    if ($word.Documents.Count -gt 0) { throw 'An isolated Word session is required' }
    $private = $true
    $word.Visible = $false
    $word.DisplayAlerts = 0
    $word.AutomationSecurity = 3
    $doc = $word.Documents.Open($source, $false, $true, $false)
    $doc.Repaginate()
    $pages = $doc.ComputeStatistics(2)
    Write-Output "Word $($word.Version) pages $pages, tables $($doc.Tables.Count), charts $($doc.InlineShapes.Count)"
    if (-not $Draft -and $pages -ne 10) { throw "Unexpected page count $pages" }
    $doc.ExportAsFixedFormat($pdf, 17)
} finally {
    if ($doc) {
        $doc.Close(0)
        [void][System.Runtime.InteropServices.Marshal]::FinalReleaseComObject($doc)
    }
    if ($word) {
        if ($private -and $word.Documents.Count -eq 0) { $word.Quit(0) }
        [void][System.Runtime.InteropServices.Marshal]::FinalReleaseComObject($word)
    }
}
pdftotext -layout $pdf (Join-Path $qa "$tag.txt")
if ($LASTEXITCODE -ne 0) { throw 'Text export failed' }
pdftoppm -png -r 108 $pdf (Join-Path $qa $tag)
if ($LASTEXITCODE -ne 0) { throw 'PNG export failed' }
Write-Output "Review every $tag-*.png in .cache/word3."
