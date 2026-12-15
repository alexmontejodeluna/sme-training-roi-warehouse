# Alejandro Montejo de Luna · Gráfico reproducible en Windows con System.Drawing
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$data = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'resumen.json') -Raw -Encoding utf8 | ConvertFrom-Json
if ($data.n -ne 30 -or $data.first * $data.observed -ne $data.passed * $data.n) {throw 'Comprueba los datos del ejercicio'}
$font = 'Segoe UI'
$ink = '#102F3D'
$quiet = '#395765'
$teal = '#007463'
$orange = '#C94B1C'
$bmp = [System.Drawing.Bitmap]::new(1560,1170)
$surface = [System.Drawing.Graphics]::FromImage($bmp)
$surface.SmoothingMode = 'AntiAlias'
$surface.TextRenderingHint = 'AntiAliasGridFit'
function New-PlotBrush($hex) {return [System.Drawing.SolidBrush]::new([System.Drawing.ColorTranslator]::FromHtml($hex))}
function Write-PlotText($s,$x,$y,$size,$color,$weight='Regular') {
    $brush=New-PlotBrush $color
    $face=[System.Drawing.Font]::new($font,[float]$size,[System.Drawing.FontStyle]$weight,[System.Drawing.GraphicsUnit]::Pixel)
    $surface.DrawString([string]$s,$face,$brush,[float]$x,[float]$y)
    $face.Dispose()
    $brush.Dispose()
}
function Paint-Block($x,$y,$w,$h,$hex) {
    $brush=New-PlotBrush $hex
    $surface.FillRectangle($brush,[float]$x,[float]$y,[float]$w,[float]$h)
    $brush.Dispose()
}
$cream='#F7F5EB'
$gold='#FFE29D'
$white='#FFFFFF'
$red='#B33925'
$rate=[int](100*$data.first/$data.n)
Paint-Block 0 0 1560 1170 $cream
Paint-Block 74 64 34 34 $teal
Write-PlotText 'IA EN LA EMPRESA    /    EVALUACIÓN DEL APRENDIZAJE' 128 55 31 $teal Bold
Write-PlotText "¿El mismo $rate % una semana después?" 66 124 76 $ink Bold
Write-PlotText 'Una tarea con ayuda y otra sin asistente. Cada casilla representa un caso sintético.' 74 238 36 $quiet
function Show-Group($x,$title,$passed,$observed) {
    $fail=$observed-$passed
    $missing=$data.n-$observed
    Paint-Block $x 339 692 467 $white
    Write-PlotText $title ($x+30) 364 34 $quiet Bold
    Write-PlotText "$passed de $observed" ($x+27) 416 69 $ink Bold
    Write-PlotText "$rate %" ($x+455) 421 64 $teal Bold
    for($i=0;$i -lt $data.n;$i++){
        $xx=$x+35+63*($i%10)
        $yy=542+63*[math]::Floor($i/10)
        if($i -lt $passed){
            Paint-Block $xx $yy 53 53 $teal
            $pen=[System.Drawing.Pen]::new([System.Drawing.Color]::White,5)
            $surface.DrawLine($pen,[int]($xx+12),[int]($yy+26),[int]($xx+23),[int]($yy+37))
            $surface.DrawLine($pen,[int]($xx+23),[int]($yy+37),[int]($xx+41),[int]($yy+15))
            $pen.Dispose()
        }elseif($i -lt $observed){
            Paint-Block $xx $yy 53 53 $red
            Write-PlotText '×' ($xx+5) ($yy-5) 41 $white Bold
        }else{
            Paint-Block $xx $yy 53 53 $gold
            Write-PlotText '?' ($xx+12) ($yy-2) 38 $ink Bold
        }
    }
    Write-PlotText "$passed superan  ·  $fail no superan  ·  $missing sin evaluar" ($x+30) 737 29 $ink
}
Show-Group 74 'Taller  /  Con apoyo' $data.first $data.n
Show-Group 794 'Día 7  /  Sin asistente' $data.passed $data.observed
Paint-Block 74 845 1412 202 $ink
Write-PlotText "Objetivo del grupo completo     $($data.threshold) %   ·   $($data.target) de $($data.n)" 115 870 40 '#99E6CF' Bold
Write-PlotText "Para alcanzarlo, tendrían que superar la prueba al menos" 115 935 37 $white
Write-PlotText "$($data.needed) de los $($data.unknown) casos pendientes." 115 983 37 $gold Bold
Write-PlotText 'Alejandro Montejo de Luna' 73 1080 33 $ink Bold
Write-PlotText 'Simulación docente   /   Datos sintéticos' 866 1082 31 $quiet
$bmp.Save((Join-Path $PSScriptRoot 'seguimiento.png'),[System.Drawing.Imaging.ImageFormat]::Png)
$surface.Dispose()
$bmp.Dispose()
