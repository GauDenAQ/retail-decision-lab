# Edit an embedded workbook through Word ChartData on an expendable QA copy.
# Requires exclusive use of Excel. Never start if an Excel process is running.
param([ValidateSet(1,2)][int]$Chart = 1)
$ErrorActionPreference = 'Stop'
if (Get-Process -Name EXCEL -ErrorAction SilentlyContinue) {
    throw "Excel is in use. Leave current sessions untouched and retry another time."
}
$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../..')).Path
$source = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot 'Dispatch_Review.docx')).Path
$before = (Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash
$qa = Join-Path $root '.cache/dispatch-word'
[void][IO.Directory]::CreateDirectory($qa)
$file = Join-Path $qa "edit-$Chart.docx"
$pdf = Join-Path $qa "edit-$Chart.pdf"
$txt = Join-Path $qa "edit-$Chart.txt"
Copy-Item -LiteralPath $source -Destination $file -Force
$word = $doc = $book = $excel = $data = $native = $null
$ownWord = $ownExcel = $false
$first = if ($Chart -eq 1) { 33.0 } else { -3561.3075 }
$test = if ($Chart -eq 1) { 37.0 } else { -2999.0 }
try {
    $word = New-Object -ComObject Word.Application
    if ($word.Documents.Count -ne 0) { throw 'An isolated Word session is required' }
    $ownWord = $true
    $word.Visible = $false
    $word.DisplayAlerts = 0
    $word.AutomationSecurity = 3
    $doc = $word.Documents.Open($file, $false, $false, $false)
    $native = $doc.InlineShapes.Item($Chart).Chart
    $data = $native.ChartData
    if ($data.IsLinked) { throw "Unexpected external dataset" }
    if (Get-Process -Name EXCEL -ErrorAction SilentlyContinue) { throw "Excel is in use" }
    $data.Activate()
    $book = $data.Workbook
    $excel = $book.Application
    if ($excel.Workbooks.Count -ne 1 -or $book.Sheets.Item(1).Name -ne 'Data') {
        throw 'Expected one isolated workbook'
    }
    $ownExcel = $true
    $excel.Visible = $false
    $excel.DisplayAlerts = $false
    $sheet = $book.Sheets.Item('Data')
    $cell = $sheet.Range('B2')
    if ([Math]::Abs([double]$cell.Value2 - $first) -gt 0.000001) { throw 'Unexpected initial value' }
    $cell.Value2 = [double]$test
    $excel.Calculate()
    $native.Refresh()
    [void]$book.Close($true)
    $book = $null
    $native.Refresh()
    $doc.Repaginate()
    $doc.ExportAsFixedFormat($pdf,17)
    Write-Output "Chart $Chart set B2 from $first to $test on a QA copy."
} finally {
    if ($book -and $ownExcel) { try { [void]$book.Close($false) } catch {} }
    if ($excel -and $ownExcel) {
        try { if ($excel.Workbooks.Count -eq 0) { $excel.Quit() } } catch {}
    }
    if ($doc) { $doc.Close(0) }
    if ($word -and $ownWord -and $word.Documents.Count -eq 0) { $word.Quit(0) }
    foreach ($item in @($cell,$sheet,$book,$excel,$data,$native,$doc,$word)) {
        if ($item) { try { [void][Runtime.InteropServices.Marshal]::FinalReleaseComObject($item) } catch {} }
    }
}
$page = $Chart + 6
pdftotext -layout -f $page -l $page $pdf $txt
if ($LASTEXITCODE) { throw "QA copy export failed" }
$updated = Get-Content -LiteralPath $txt -Raw -Encoding utf8
if ($updated -notmatch "(?m)(?<!\S)$test(?!\S)") { throw "Edited value missing from rendered chart" }
if ($before -ne (Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash) { throw "Original changed" }
Write-Output "Rendered label $test confirmed. Original unchanged."
