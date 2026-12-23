# 把一个文件夹里的截图拼成总览图:sheet.ps1 <文件夹> <输出> [开始] [张数]
param($Dir, $Out, $Start = 0, $Count = 12)
Add-Type -AssemblyName System.Drawing
$f = @(Get-ChildItem $Dir -Filter *.png | Sort-Object Name | Select-Object -Skip $Start -First $Count)
$w = 640; $h = 360; $cols = 3; $rows = [Math]::Ceiling($f.Count / $cols)
$b = New-Object Drawing.Bitmap ($w * $cols), ($h * $rows)
$g = [Drawing.Graphics]::FromImage($b)
for ($i = 0; $i -lt $f.Count; $i++) {
  $m = [Drawing.Image]::FromFile($f[$i].FullName)
  $g.DrawImage($m, ($i % $cols) * $w, [Math]::Floor($i / $cols) * $h, $w, $h); $m.Dispose()
}
$b.Save($Out); $g.Dispose(); $b.Dispose()
