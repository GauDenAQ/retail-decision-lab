# Optional Windows review on a machine with PowerPoint. Open only the generated deck.
[CmdletBinding()]
param([string]$Folder = $PSScriptRoot)
$ErrorActionPreference = 'Stop'
$source = (Resolve-Path -LiteralPath (Join-Path $Folder 'Portfolio_Brief.pptx')).Path
$manifest = Get-Content -LiteralPath (Join-Path $Folder 'manifest.json') -Raw -Encoding utf8 | ConvertFrom-Json
if ((Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant() -ne $manifest.deck_sha256) {
    throw "PPTX does not match the checked manifest"
}
$report = Join-Path $PSScriptRoot ('.cache/render-' + [guid]::NewGuid().ToString('N').Substring(0,10))
[void](New-Item -ItemType Directory -Path $report)
$app = New-Object -ComObject PowerPoint.Application
$deck = $null
try {
    $deck = $app.Presentations.Open($source, -1, 0, 0)
    if ($deck.Slides.Count -ne 12) { throw 'Unexpected slide count' }
    $sizes = @()
    foreach ($slide in $deck.Slides) {
        $i = $slide.SlideIndex
        $slide.Export((Join-Path $report ('s{0:D2}.png' -f $i)), 'PNG', 1280, 720)
        foreach ($item in $slide.Shapes) {
            if ($item.HasTextFrame -eq -1 -and $item.TextFrame.HasText -eq -1) {
                $t=$item.TextFrame.TextRange
                $sizes += [pscustomobject]@{Slide=$i;Name=$item.Name;Lines=$t.Lines().Count;
                    Height=[Math]::Round($item.Height,1);Used=[Math]::Round($t.BoundHeight,1);
                    Width=[Math]::Round($item.Width,1);Full=[Math]::Round($t.BoundWidth,1)}
            }
        }
    }
    $params = @{}
    if ($PSVersionTable.PSVersion.Major -lt 6) { $params['NoTypeInformation'] = $true }
    $sizes | Export-Csv -LiteralPath (Join-Path $report 'geometry.csv') -Encoding utf8 @params
    $sizes | Where-Object {($_.Used -gt $_.Height+2) -or ($_.Full -gt $_.Width+2) -or ($_.Name -eq 'Title' -and $_.Lines -gt 1 -and $_.Slide -gt 1)} | Format-Table
    Write-Output $report
} finally {
    if ($null -ne $deck) { $deck.Close(); [void][Runtime.InteropServices.Marshal]::ReleaseComObject($deck) }
    [void][Runtime.InteropServices.Marshal]::ReleaseComObject($app)
}
