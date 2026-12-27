# Optional PowerPoint check. Modify only disposable, untitled copies of a verified deck.
[CmdletBinding()]
param([string]$Folder = $PSScriptRoot)
$ErrorActionPreference = 'Stop'
$source = (Resolve-Path -LiteralPath (Join-Path $Folder 'Portfolio_Brief.pptx')).Path
$spec = Get-Content -LiteralPath (Join-Path $Folder 'manifest.json') -Raw -Encoding utf8 | ConvertFrom-Json
function Assert-PortfolioSource {
    if ((Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant() -ne $spec.deck_sha256) {
        throw 'PowerPoint file does not match the supplied manifest.'
    }
}
Assert-PortfolioSource
$work = Join-Path $PSScriptRoot ('.cache/exercise-' + [guid]::NewGuid().ToString('N').Substring(0,10))
[void](New-Item -ItemType Directory -Path $work)
$application = New-Object -ComObject PowerPoint.Application
$initialWidths = @{}
$footerName = $null
$deck = $null
try {
    $start = $source
    foreach ($stage in @('edited','restored')) {
        $target = Join-Path $work ($stage + '.pptx')
        $delta = [int]($stage -eq 'edited')
        $footer = if ($delta) { $spec.notice+' (QA)' } else { $spec.notice }
        $deck = $application.Presentations.Open($start,0,-1,0)
        if (-not $footerName) {
            foreach ($item in $deck.Slides.Item(2).Master.Shapes) {
                if ($item.HasTextFrame -eq -1 -and $item.TextFrame.TextRange.Text -eq $spec.notice) {
                    $footerName = $item.Name
                }
            }
            if (-not $footerName) { throw 'No footer on the shared master' }
        }
        $deck.Slides.Item(2).Master.Shapes.Item($footerName).TextFrame.TextRange.Text = $footer
        foreach ($s in $deck.Slides) {
            $i = $s.SlideIndex
            $page = $spec.pages[$i-1]
            foreach ($item in $s.Shapes) {
                if ($item.HasTable -eq -1) {
                    $t = $item.Table
                    $t.Cell(1,1).Shape.TextFrame.TextRange.Text = if ($delta) { "A$i" } else { $page.tables[0][0][0] }
                    $t.Cell($t.Rows.Count,$t.Columns.Count).Shape.TextFrame.TextRange.Text =
                        if ($delta) { "Z$i" } else { $page.tables[0][-1][-1] }
                }
                if ($item.HasChart -eq -1) {
                    if ($delta) { $initialWidths[$i] = $item.Width }
                    $item.Width = $initialWidths[$i] - 5*$delta
                    $chart = $item.Chart
                    if ($chart.ChartData.IsLinked) { throw "External chart on slide $i" }
                    $meta = $page.charts[0]
                    $count = $meta.values.Count
                    $book = $chart.ChartData.Workbook
                    $sheet = $book.Worksheets.Item(1)
                    if ($sheet.Cells.Item(2,2).Value2 -ne ($meta.values[0]+1-$delta) -or
                        $sheet.Cells.Item(($count+4),1).Value2 -ne $meta.source) {
                        throw "Unexpected embedded values on slide $i"
                    }
                    $sheet.Cells.Item(2,2).Value2 = [double]($meta.values[0]+$delta)
                    # Refresh alone may leave PowerPoint's series cache unchanged.
                    $chart.SetSourceData(("='Chart Data'!" + '$A$1:$B$' + ($count+1)),2)
                    $chart.Refresh()
                    $book.Close($true)
                    $chart.Refresh()
                }
            }
        }
        $deck.SaveAs($target,24)
        $deck.Close()
        [void][Runtime.InteropServices.Marshal]::ReleaseComObject($deck)
        $deck = $null
        $deck = $application.Presentations.Open($target,-1,0,0)
        $tables = 0
        $charts = 0
        foreach ($s in $deck.Slides) {
            $i = $s.SlideIndex
            $page = $spec.pages[$i-1]
            if ($i -gt 1 -and $s.Master.Shapes.Item($footerName).TextFrame.TextRange.Text -ne $footer) {
                throw "Body master mismatch on slide $i"
            }
            foreach ($item in $s.Shapes) {
                if ($item.HasTable -eq -1) {
                    $t = $item.Table
                    $first = if ($delta) { "A$i" } else { $page.tables[0][0][0] }
                    $last = if ($delta) { "Z$i" } else { $page.tables[0][-1][-1] }
                    if ($t.Cell(1,1).Shape.TextFrame.TextRange.Text -ne $first -or
                        $t.Cell($t.Rows.Count,$t.Columns.Count).Shape.TextFrame.TextRange.Text -ne $last) {
                        throw "Table mismatch on slide $i"
                    }
                    $tables++
                }
                if ($item.HasChart -eq -1) {
                    $chart = $item.Chart
                    $values = $chart.SeriesCollection(1).Values
                    $sheet = $chart.ChartData.Workbook.Worksheets.Item(1)
                    $meta = $page.charts[0]
                    foreach ($j in 0..($meta.values.Count-1)) {
                        $expected = $meta.values[$j] + [int]($j -eq 0)*$delta
                        if ($sheet.Cells.Item(($j+2),2).Value2 -ne $expected -or
                            $values.GetValue(($values.GetLowerBound(0)+$j)) -ne $expected) {
                            throw "Series mismatch on slide $i"
                        }
                    }
                    if ([Math]::Abs($item.Width - $initialWidths[$i] + 5*$delta) -gt 0.1) {
                        throw "Resize failed on slide $i"
                    }
                    $charts++
                }
            }
            if ($i -in @(2,3,5,8,11)) {
                $s.Export((Join-Path $work ('{0}-{1:D2}.png' -f $stage,$i)), 'PNG', 1280, 720)
            }
        }
        if ($tables -ne 6 -or $charts -ne 3 -or $deck.Slides.Count -ne 12) { throw 'Incorrect shape counts' }
        $deck.Close()
        [void][Runtime.InteropServices.Marshal]::ReleaseComObject($deck)
        $deck = $null
        Assert-PortfolioSource
        Write-Output "$stage verified on PowerPoint $($application.Version)"
        $start = $target
    }
    Write-Output $work
} finally {
    if ($null -ne $deck) {
        $deck.Saved = -1
        $deck.Close()
        [void][Runtime.InteropServices.Marshal]::ReleaseComObject($deck)
    }
    [void][Runtime.InteropServices.Marshal]::ReleaseComObject($application)
}
