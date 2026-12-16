using namespace Windows.Media.Ocr
using namespace Windows.Globalization
using namespace Windows.Graphics.Imaging

# OCR a PNG using the recogniser that ships with Windows, and print every
# recognised line with its bounding box as JSON. PowerShell 5.1 is used
# because it can await WinRT operations through System.Runtime.WindowsRuntime.
#
# Usage: ocr.ps1 -Path shot.png [-Language zh-Hans-CN] [-Region x,y,w,h] [-Scale 2]

param(
  [Parameter(Mandatory = $true)][string]$Path,
  [string]$Language = 'zh-Hans-CN',
  [string]$Region,
  [int]$Scale = 2
)

$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$OutputEncoding = [System.Text.UTF8Encoding]::new($false)

Add-Type -AssemblyName System.Runtime.WindowsRuntime
Add-Type -AssemblyName System.Drawing

if (-not (Test-Path -LiteralPath $Path)) { throw "no such image: $Path" }

$asTaskGeneric = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
  $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and
  $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
})[0]

function Await-Operation($operation, $resultType) {
  $method = $asTaskGeneric.MakeGenericMethod($resultType)
  $task = $method.Invoke($null, @($operation))
  $task.Wait(-1) | Out-Null
  return $task.Result
}

$offsetX = 0
$offsetY = 0
$source = [System.Drawing.Image]::FromFile((Resolve-Path -LiteralPath $Path).Path)
try {
  if ($Region) {
    $parts = $Region.Split(',')
    $offsetX = [int]$parts[0]
    $offsetY = [int]$parts[1]
    $rect = New-Object System.Drawing.Rectangle($offsetX, $offsetY, [int]$parts[2], [int]$parts[3])
    $cropped = New-Object System.Drawing.Bitmap($rect.Width, $rect.Height)
    $graphics = [System.Drawing.Graphics]::FromImage($cropped)
    $graphics.DrawImage($source, (New-Object System.Drawing.Rectangle(0, 0, $rect.Width, $rect.Height)),
      $rect, [System.Drawing.GraphicsUnit]::Pixel)
    $graphics.Dispose()
    $source.Dispose()
    $source = $cropped
  }
  if ($Scale -gt 1) {
    $scaled = New-Object System.Drawing.Bitmap(
      [int]($source.Width * $Scale), [int]($source.Height * $Scale))
    $graphics = [System.Drawing.Graphics]::FromImage($scaled)
    $graphics.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    $graphics.DrawImage($source, 0, 0, $scaled.Width, $scaled.Height)
    $graphics.Dispose()
    $source.Dispose()
    $source = $scaled
  }
  $stream = New-Object System.IO.MemoryStream
  $source.Save($stream, [System.Drawing.Imaging.ImageFormat]::Png)
  $stream.Position = 0
} finally {
  if ($source) { $source.Dispose() }
}

$decoderType = [Windows.Graphics.Imaging.BitmapDecoder, Windows.Foundation, ContentType=WindowsRuntime]
$bitmapType = [Windows.Graphics.Imaging.SoftwareBitmap, Windows.Foundation, ContentType=WindowsRuntime]
$engineType = [Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType=WindowsRuntime]
$resultType = [Windows.Media.Ocr.OcrResult, Windows.Foundation, ContentType=WindowsRuntime]

try {
  $randomAccess = [System.IO.WindowsRuntimeStreamExtensions]::AsRandomAccessStream($stream)
  $decoder = Await-Operation ($decoderType::CreateAsync($randomAccess)) $decoderType
  $bitmap = Await-Operation ($decoder.GetSoftwareBitmapAsync()) $bitmapType

  $languageType = 'Windows.Globalization.Language, Windows.Foundation, ContentType=WindowsRuntime'
  $engine = $engineType::TryCreateFromLanguage((New-Object $languageType -ArgumentList $Language))
  if ($null -eq $engine) { $engine = $engineType::TryCreateFromUserProfileLanguages() }
  if ($null -eq $engine) { throw 'no OCR recogniser is available for the requested language' }

  $watch = [System.Diagnostics.Stopwatch]::StartNew()
  $result = Await-Operation ($engine.RecognizeAsync($bitmap)) $resultType
  $watch.Stop()
} finally {
  $stream.Dispose()
}

$factor = if ($Scale -gt 1) { $Scale } else { 1 }
$lines = @()
foreach ($line in $result.Lines) {
  $words = @($line.Words)
  if ($words.Count -eq 0) { continue }
  $minX = [double]::MaxValue
  $minY = [double]::MaxValue
  $maxX = [double]::MinValue
  $maxY = [double]::MinValue
  foreach ($word in $words) {
    $box = $word.BoundingRect
    $wx = [double](@($box.X)[0])
    $wy = [double](@($box.Y)[0])
    $ww = [double](@($box.Width)[0])
    $wh = [double](@($box.Height)[0])
    if ($wx -lt $minX) { $minX = $wx }
    if ($wy -lt $minY) { $minY = $wy }
    if (($wx + $ww) -gt $maxX) { $maxX = $wx + $ww }
    if (($wy + $wh) -gt $maxY) { $maxY = $wy + $wh }
  }
  $lines += [ordered]@{
    text   = $line.Text
    x      = [int]($offsetX + $minX / $factor)
    y      = [int]($offsetY + $minY / $factor)
    width  = [int](($maxX - $minX) / $factor)
    height = [int](($maxY - $minY) / $factor)
  }
}

[ordered]@{
  language  = $engine.RecognizerLanguage.LanguageTag
  lineCount = $lines.Count
  elapsedMs = [int]$watch.ElapsedMilliseconds
  lines     = $lines
} | ConvertTo-Json -Depth 5 -Compress
