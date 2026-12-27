#requires -Version 7.0
# Render the two teaching figures directly from the verified CSV on Windows.
[CmdletBinding()]
param([switch]$Check)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$source = Join-Path $PSScriptRoot 'frontier.csv'
$target = Join-Path $PSScriptRoot 'frontier.png'
$content = [IO.File]::ReadAllText($source).Replace("`r`n", "`n")
$bytes = [Text.Encoding]::UTF8.GetBytes($content)
$expected = '096cfa7ae541d9aed2fa853e5815cc24de78db7185ae48755b86b85c55404d23'
if ([Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($bytes)) -ne $expected) {
    throw 'Unexpected CSV. Check the reviewed release first.'
}
$rows = ConvertFrom-Csv -InputObject $content
if ($rows.Length -ne 1537) { throw 'Incomplete input.' }
$image = [Drawing.Bitmap]::new(1480,930)
$g = [Drawing.Graphics]::FromImage($image)
$g.Clear([Drawing.Color]::White)
$g.SmoothingMode = [Drawing.Drawing2D.SmoothingMode]::AntiAlias
$g.TextRenderingHint = [Drawing.Text.TextRenderingHint]::AntiAliasGridFit
$navy = '#102C47'
$slate = '#425874'
$blue = '#2057AA'
$teal = '#007769'
$red = '#B2392A'
$violet = '#784797'

function Draw-GraphLabel {
    param([string]$Text,[single]$X,[single]$Y,[int]$Size,[string]$Color,
          [string]$Align='Near',[switch]$Bold)
    $style = if ($Bold) { 'Bold' } else { 'Regular' }
    $font = [Drawing.Font]::new("Segoe UI",$Size,[Drawing.FontStyle]$style,[Drawing.GraphicsUnit]::Pixel)
    $fmt = [Drawing.StringFormat]::new()
    $fmt.Alignment = [Drawing.StringAlignment]$Align
    $ink = [Drawing.SolidBrush]::new([Drawing.ColorTranslator]::FromHtml($Color))
    $g.DrawString($Text,$font,$ink,[Drawing.PointF]::new($X,$Y),$fmt)
    $ink.Dispose()
    $fmt.Dispose()
    $font.Dispose()
}
function Draw-GraphLine {
    param([single]$X,[single]$Y,[single]$EndX,[single]$EndY,
          [string]$Color,[single]$Width=1.5,[switch]$Dash)
    $pen = [Drawing.Pen]::new([Drawing.ColorTranslator]::FromHtml($Color),$Width)
    if ($Dash) { $pen.DashStyle = 'Dash' }
    $g.DrawLine($pen,$X,$Y,$EndX,$EndY)
    $pen.Dispose()
}

$left = 118
$right = 1410
$width = $right - $left
function Draw-BudgetFrame {
    param([int[]]$Ticks)
    $labels = '0','1,536','3,072','4,608','6,144'
    for ($i=0; $i -le 4; $i++) {
        $x = $left + $width * $i / 4
        if ($i -eq 2) { Draw-GraphLine $x $top $x $bottom '#87A4BF' 2 -Dash }
        else { Draw-GraphLine $x $top $x $bottom '#E3EBF0' }
        if ($bottom -gt 600) { Draw-GraphLabel $labels[$i] $x ($bottom+7) 21 $navy Center }
    }
    foreach ($t in $Ticks) {
        $y = $bottom - ($t-$low) * ($bottom-$top) / ($high-$low)
        if ($t -eq 0) { Draw-GraphLine $left $y $right $y $slate 2 }
        else { Draw-GraphLine $left $y $right $y '#E3EBF0' }
        Draw-GraphLabel $t ($left-18) ($y-14) 20 $slate Far
    }
}
function Draw-BudgetCurve {
    param([string]$A,[string]$B,[double]$Factor,[string]$Color,[switch]$Dash)
    $points = [Drawing.PointF[]]::new($rows.Length)
    for ($i=0; $i -lt $rows.Length; $i++) {
        $x = $left + [double]$rows[$i].budget_vnd * $width / 6144000
        $delta = [double]$rows[$i].$A
        if ($B) { $delta -= [double]$rows[$i].$B }
        $z = $delta / $Factor
        if ($z -lt $low -or $z -gt $high) { throw 'Outside plotting limits.' }
        $y = $bottom - ($z-$low) * ($bottom-$top) / ($high-$low)
        $points[$i] = [Drawing.PointF]::new($x,$y)
    }
    $pen = [Drawing.Pen]::new([Drawing.ColorTranslator]::FromHtml($Color),3.2)
    $pen.LineJoin = 'Round'
    if ($Dash) { $pen.DashStyle = 'Dash' }
    $g.DrawLines($pen,$points)
    $pen.Dispose()
}
function Draw-LegendItem {
    param([string]$Text,[int]$X,[int]$Y,[string]$Color,[switch]$Dash)
    Draw-GraphLine $X ($Y+14) ($X+50) ($Y+14) $Color 4 -Dash:$Dash
    Draw-GraphLabel $Text ($X+59) $Y 21 $Color -Bold
}

Draw-GraphLabel 'P10    /    GIỮ CHÂN KHÁCH HÀNG                                    32 DANH MỤC PHÁT TRIỂN     •     90 NGÀY' 54 20 20 $slate -Bold
Draw-GraphLabel 'Khi quỹ tăng, lợi ích còn tùy hiệu quả hỗ trợ' 52 52 41 $navy -Bold
Draw-GraphLabel 'Mỗi điểm là trung bình của 32 lịch tại cùng quỹ. Đường dọc nét đứt chỉ quỹ gốc 3.072.000 đồng.' 54 111 23 $slate
Draw-GraphLabel 'Kỳ vọng ròng, triệu đồng' 54 171 25 $navy -Bold
Draw-LegendItem 'T cơ sở' 469 172 $teal
Draw-LegendItem 'T khi giảm hiệu quả' 665 172 $red
Draw-LegendItem 'Cận biết xác suất cơ sở' 1025 172 $violet -Dash

$top=218; $bottom=478; $low=-12; $high=14
Draw-BudgetFrame @(-10,-5,0,5,10)
Draw-BudgetCurve 'upper_future' '' 1000000 $violet -Dash
Draw-BudgetCurve 'T_future' '' 1000000 $teal
Draw-BudgetCurve 'T_shock' '' 1000000 $red
Draw-GraphLabel '0 là giá trị của việc không liên hệ. Cận chỉ dùng để chấm sau khi đã chốt lịch.' $left 486 20 $slate

Draw-GraphLabel 'Chênh lệch ở kịch bản cơ sở, nghìn đồng' 54 550 25 $navy -Bold
Draw-LegendItem 'T trừ R' 775 550 $blue
Draw-LegendItem 'T trừ phương án tỷ số' 1025 550 $teal
$top=597; $bottom=775; $low=-18; $high=190
Draw-BudgetFrame @(0,50,100,150)
Draw-BudgetCurve 'T_future' 'R_future' 1000 $blue
Draw-BudgetCurve 'T_future' 'ratio_future' 1000 $teal
Draw-GraphLabel 'Giới hạn quỹ, triệu đồng' 764 819 22 $navy Center -Bold
Draw-GraphLine 54 863 1426 863 '#DCE4EC'
Draw-GraphLabel $rows[0].notice 54 881 21 $slate
Draw-GraphLabel 'RDL-121    /    frontier.csv' 1426 881 20 $slate Far

$buffer = [IO.MemoryStream]::new()
$image.Save($buffer,[Drawing.Imaging.ImageFormat]::Png)
$g.Dispose()
$image.Dispose()
$rendered=$buffer.ToArray()
$buffer.Dispose()
$digest = [Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($rendered))
# Two GDI antialiasing variants, differing in twelve pixels on the first line.
$accepted = @(
    '4ED3DEA4F53D871CA0FBE4192EF19BBF8A70CF8A81994F5D8FED398B5A7D532C',
    'CEA0DD931966552D6AEDE30BE52BB145DB1E3162ACE257CAC320BB24F785CD67'
)
if ($Check) {
    $saved = [IO.File]::ReadAllBytes($target)
    $actual = [Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($saved))
    if ($actual -notin $accepted -or $digest -notin $accepted) {
        throw 'Unrecognized PNG. Check the font and graphics engine.'
    }
    Write-Output ("Stored PNG  " + $actual)
} else {
    $dest = [IO.File]::Open($target,'CreateNew','Write')
    try { $dest.Write($rendered,0,$rendered.Length) } finally { $dest.Dispose() }
}
Write-Output $rows[0].notice
Write-Output ('Rendered    ' + $digest)
