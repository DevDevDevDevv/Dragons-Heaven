# All decks of the airship on one sheet, with the names of the rooms, for people to look at.
#   powershell -ExecutionPolicy Bypass -File ArtCollection\Tools\dh_ship\plan_sheet.ps1 <out.png>
param([Parameter(Mandatory)][string]$Out, [double]$S = 5.2)
Add-Type -AssemblyName System.Drawing
$root = Split-Path (Split-Path (Split-Path $PSScriptRoot))
$o = Get-Content (Join-Path $root 'Content\DragonsHeaven\Data\airship.json') -Raw -Encoding UTF8 | ConvertFrom-Json
function C($h, $a = 255) { [System.Drawing.Color]::FromArgb($a, [Convert]::ToInt32($h.Substring(0, 2), 16), [Convert]::ToInt32($h.Substring(2, 2), 16), [Convert]::ToInt32($h.Substring(4, 2), 16)) }
$paper = C 'EFE4CB'; $ink = C '2B211B'; $red = C '9A3F2C'
$tint = @{ Hold = 'C9B48C'; Engines = 'C98F62'; Service = 'B8BD94'; Crew = '9FB6A8'; Works = 'A6B0C2'; Officers = 'CFA77F'; Research = 'D2907A'; Command = 'C7B1C4'; Roof = 'D8CBA6' }
$decks = @(@(5, 'Deck 1  Holds and engines'), @(20, 'Deck 2  Service: workshops, mess, weapons'), @(26, 'Deck 3  Crew: barracks, sick bay, drill'), @(32, 'Deck 4  Works: communications, laboratory, tests'), @(38, 'Deck 5  Officers, research and the archive'), @(46, 'Deck 6  Command'), @(66, 'Deck 7  Observation dome'), @(72, 'Deck 8  Roof platform'))
$x0 = -108; $y0 = -92; $W = [int](218 * $S); $H = [int](184 * $S); $gap = 34; $top = 110
$rowsH = @($H, $H, $H, [int]($H * 0.42))
$bw = 2 * $W + 3 * $gap; $bh = $top + ($rowsH | Measure-Object -Sum).Sum + 4 * ($gap + 34)
$b = New-Object System.Drawing.Bitmap $bw, ([int]$bh)
$g = [System.Drawing.Graphics]::FromImage($b); $g.SmoothingMode = 'AntiAlias'; $g.TextRenderingHint = 'AntiAliasGridFit'; $g.Clear($paper)
function Fo($n, $s, $b) { New-Object System.Drawing.Font -ArgumentList $n, ([single]$s), ([System.Drawing.FontStyle]$b), ([System.Drawing.GraphicsUnit]::Pixel) }
$big = Fo 'Georgia' 42 'Bold'; $mid = Fo 'Georgia' 25 'Bold'; $f = Fo 'Segoe UI' 17 'Bold'; $sm = Fo 'Segoe UI' 18 'Regular'
$bi = New-Object System.Drawing.SolidBrush $ink; $bred = New-Object System.Drawing.SolidBrush $red
$fmt = New-Object System.Drawing.StringFormat; $fmt.Alignment = 'Center'; $fmt.LineAlignment = 'Center'
$g.DrawString('The Imperial airship, deck by deck', $big, $bi, $gap, 18)
$g.DrawString("300 m long, 190 m wide, 95 m high.  $($o.rooms.Count) rooms, $($o.stairs.Count) stair houses, $($o.lifts.Count) lifts, $($o.ladders.Count) ladders, $($o.vents.Count) separate vents.  Red: locked.  Pink: vents.  The nose is on the right.", $sm, $bi, ($gap + 4), 68)
$i = 0; $oy = $top
foreach ($d in $decks) {
	$z = $d[0]; $col = $i % 2; $row = [math]::Floor($i / 2)
	if ($col -eq 0 -and $i -gt 0) { $oy += $rowsH[$row - 1] + $gap + 34 }
	$ox = $gap + $col * ($W + $gap); $oh = $rowsH[$row]; $shift = if ($z -eq 66) { -[int]($H * 0.58) } elseif ($row -eq 3) { -[int]($H * 0.29) } else { 0 }
	function PX($x) { [float]($ox + ($x - $x0) * $S) }
	function PY($y) { [float]($oy + 34 + $shift + ($y - $y0) * $S) }
	$g.DrawString($d[1], $mid, $bi, $ox, $oy)
	$g.SetClip((New-Object System.Drawing.Rectangle $ox, ($oy + 34), $W, $oh))
	# the hull at this height, faint
	$hull = New-Object System.Drawing.SolidBrush (C '8C7A5C' 40)
	$g.FillRectangle($hull, (PX -120), (PY -34), [float](250 * $S), [float](68 * $S))
	if ($z -ge 14) { foreach ($s1 in -1, 1) { $ya = if ($s1 -lt 0) { -95 } else { 29 }; $g.FillEllipse($hull, (PX -70), (PY $ya), [float](180 * $S), [float](66 * $S)) } }
	foreach ($r in ($o.rooms | Where-Object { $_.z -eq $z })) {
		$x = PX $r.box[0]; $y = PY $r.box[1]; $w1 = [float](($r.box[2] - $r.box[0]) * $S); $h1 = [float](($r.box[3] - $r.box[1]) * $S)
		$br = New-Object System.Drawing.SolidBrush (C $tint[$r.zone])
		$g.FillRectangle($br, $x, $y, $w1, $h1); $g.DrawRectangle((New-Object System.Drawing.Pen $ink, 3), $x, $y, $w1, $h1)
	}
	foreach ($s2 in $o.stairs) {
		if ($s2.floors[0] -le $z -and $s2.top -gt $z -and ($s2.doors | Where-Object { [math]::Abs($_.in[2] - $z) -lt 1 })) {
			$x = PX $s2.box[0]; $y = PY $s2.box[1]; $w1 = [float](($s2.box[2] - $s2.box[0]) * $S); $h1 = [float](($s2.box[3] - $s2.box[1]) * $S)
			$g.FillRectangle((New-Object System.Drawing.SolidBrush (C '5E5344')), $x, $y, $w1, $h1)
			for ($q = $x + 5; $q -lt $x + $w1 - 2; $q += 7) { $g.DrawLine((New-Object System.Drawing.Pen (C 'D9C9A4'), 2), $q, ($y + 4), $q, ($y + $h1 - 4)) }
		}
	}
	$all = @($o.doors) + @($o.stairs | ForEach-Object { $_.doors })
	foreach ($q in $all) {
		$m0 = ($q.from[0] + $q.to[0]) / 2; $m1 = ($q.from[1] + $q.to[1]) / 2
		if ([math]::Abs($q.from[2] - $z) -lt 1) {
			$c1 = if ($q.lock) { $red } else { $paper }; $half = [math]::Max($q.w, 2.2) / 2
			$pen = New-Object System.Drawing.Pen $c1, 8
			if ($q.along -eq 'x') { $g.DrawLine($pen, (PX $m0), (PY ($m1 - $half)), (PX $m0), (PY ($m1 + $half))) } else { $g.DrawLine($pen, (PX ($m0 - $half)), (PY $m1), (PX ($m0 + $half)), (PY $m1)) }
		}
	}
	foreach ($l in $o.lifts) { if ($l.floors -contains $z) { $x = PX ($l.at[0] - $l.l / 2); $y = PY ($l.at[1] - $l.w / 2); $g.FillRectangle($bi, $x, $y, [float]($l.l * $S), [float]($l.w * $S)); $g.DrawString('Lift', $sm, $bi, ($x + $l.l * $S + 2), $y) } }
	foreach ($l in $o.ladders) { if ([math]::Abs($l.z[0] - $z) -lt 1 -or [math]::Abs($l.z[1] - $z) -lt 1) { $g.FillEllipse($bi, (PX ($l.at[0] - 1)), (PY ($l.at[1] - 1)), [float](2 * $S), [float](2 * $S)) } }
	foreach ($v in $o.vents) {
		if ($v.points[0][2] -ge $z -and $v.points[0][2] -lt $z + 6) { foreach ($k in $v.lines) { $a = $v.points[$k[0]]; $c = $v.points[$k[1]]; $g.DrawLine((New-Object System.Drawing.Pen (C 'D8417E' 230), 4), (PX $a[0]), (PY $a[1]), (PX $c[0]), (PY $c[1])) } }
	}
	foreach ($r in ($o.rooms | Where-Object { $_.z -eq $z })) {
		$x = PX $r.box[0]; $y = PY $r.box[1]; $w1 = [float](($r.box[2] - $r.box[0]) * $S); $h1 = [float](($r.box[3] - $r.box[1]) * $S)
		$cr = New-Object System.Drawing.RectangleF ($x + 2), ($y + 2), ($w1 - 4), ($h1 - 4)
		if ($h1 -lt 44) { $cr = New-Object System.Drawing.RectangleF ($x - 20), ($y + 1), ($w1 + 40), ($h1 - 2) } elseif ($w1 -lt 70) { $cr = New-Object System.Drawing.RectangleF ($x - 14), ($y + 2), ($w1 + 28), ($h1 - 4) }
		$g.DrawString($r.name, $f, $bi, $cr, $fmt)
	}
	$g.ResetClip(); $i++
}
$b.Save($Out, [System.Drawing.Imaging.ImageFormat]::Png); $g.Dispose(); $b.Dispose(); "$Out"
