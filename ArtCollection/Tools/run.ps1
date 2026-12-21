param([string]$script,[string]$rest='')
$w = Split-Path -Parent $MyInvocation.MyCommand.Path
$b = 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe'
if(Test-Path $b){
  $a = @('--background','--factory-startup','--python-exit-code','3','--python',"$w\$script")
  if($rest){ $a += '--'; $a += $rest.Split(' ') }
  & $b @a 2>&1 | ForEach-Object { "$_" } | Where-Object { $_ -notmatch '^\s*$|^Blender 5|Blender quit|^\d\d:\d\d\.\d+\s+render|^Saved:|^ Time:|System.Management|CategoryInfo|FullyQualified|^\s*\+ |^At C:' }
  "exit $LASTEXITCODE"
  return
}
# Blender from the Microsoft Store: only its launcher may start it, and the launcher shows no output. bl_wrap.py writes a log instead
$l = "$env:LOCALAPPDATA\Microsoft\WindowsApps\blender-launcher.exe"
if(-not (Test-Path $l)){ "no Blender found"; "exit 2"; return }
$log = Join-Path $env:TEMP ("dh_blender_{0}.log" -f ([guid]::NewGuid().ToString('N').Substring(0,8)))
$a = @('--background','--factory-startup','--python',"`"$w\bl_wrap.py`"",'--',"`"$log`"","`"$w\$script`"")
if($rest){ $a += $rest.Split(' ') }
Start-Process $l -ArgumentList $a | Out-Null
$seen = 0; $t0 = Get-Date; $done = $false
while(-not $done){
  Start-Sleep -Milliseconds 700
  if(Test-Path $log){
    $lines = @(Get-Content $log -ErrorAction SilentlyContinue)
    for($i = $seen; $i -lt $lines.Count; $i++){
      if($lines[$i] -match '^exit -?\d+$'){ $done = $true }
      if($lines[$i] -notmatch '^\s*$'){ $lines[$i] }
    }
    $seen = $lines.Count
  } elseif(((Get-Date) - $t0).TotalSeconds -gt 90){ "Blender did not start"; "exit 2"; $done = $true }
}
Remove-Item $log -ErrorAction SilentlyContinue
