# Local visual review only. Requires desktop Word and Poppler, including pdftotext.
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../..')).Path
$source = (Resolve-Path -LiteralPath (Join-Path $root 'reports/studio/Decision_Studio.docx')).Path
$qa = Join-Path $root '.cache/word2'
[void][IO.Directory]::CreateDirectory($qa)
$pdf = Join-Path $qa 'final.pdf'
$word = $null
$doc = $null
try {
    $word = New-Object -ComObject Word.Application
    $word.Visible = $false
    $word.DisplayAlerts = 0
    $word.AutomationSecurity = 3
    $doc = $word.Documents.Open($source, $false, $true, $false)
    $doc.Repaginate()
    $pages = $doc.ComputeStatistics(2)
    if ($pages -ne 10) { throw "Check layout. Expected 10 pages, got $pages." }
    Write-Output "Word $($word.Version) pages $pages"
    $doc.ExportAsFixedFormat($pdf, 17)
} finally {
    if ($doc) {
        $doc.Close(0)
        [void][System.Runtime.InteropServices.Marshal]::FinalReleaseComObject($doc)
    }
    if ($word) {
        $word.Quit(0)
        [void][System.Runtime.InteropServices.Marshal]::FinalReleaseComObject($word)
    }
}
pdftotext -layout $pdf (Join-Path $qa 'final.txt')
if ($LASTEXITCODE -ne 0) { throw 'Text export failed' }
pdftoppm -png -r 108 $pdf (Join-Path $qa 'final')
if ($LASTEXITCODE -ne 0) { throw 'PNG export failed' }
Write-Output 'Review every final-*.png in .cache/word2.'
