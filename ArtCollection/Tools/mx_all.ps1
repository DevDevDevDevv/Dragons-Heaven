# mx_all.ps1 <prefix> [steps] [texture size] : bake, paint, look, pack one crewed mech. steps is any of b,p,l,k
param([string]$pre,[string]$steps='bpl',[int]$size=4096)
$w = "$env:TEMP\dh_$pre"
New-Item -ItemType Directory -Force $w | Out-Null
$no = '^SHELL|^   |^Info: Baking'
function Invoke-Step($name,$file,$arg){
  $t = Get-Date
  $out = & "$PSScriptRoot\run.ps1" $file $arg
  $out | Where-Object { $_ -notmatch $no }
  "$name $([int]((Get-Date)-$t).TotalSeconds) s"
  if($out[-1] -ne 'exit 0'){ "STOPPED at $name"; exit 1 }
}
if($steps -match 'b'){ Invoke-Step 'BAKE' 'mx_bake.py' "$pre $w $size" }
if($steps -match 'p'){ Invoke-Step 'PAINT' 'mx_paint.py' "$pre $w $size" }
if($steps -match 'l'){ Invoke-Step 'LOOK' 'mx_look.py' "$pre $w $w\look.png 1150 1250 40 hero" }
if($steps -match 'k'){ Invoke-Step 'PACK' 'mx_pack.py' "$pre $w $size" }
