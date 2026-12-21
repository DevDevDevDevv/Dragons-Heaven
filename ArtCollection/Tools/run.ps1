param([string]$script,[string]$rest='')
$w = Split-Path -Parent $MyInvocation.MyCommand.Path
$b = 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe'
$a = @('--background','--factory-startup','--python-exit-code','3','--python',"$w\$script")
if($rest){ $a += '--'; $a += $rest.Split(' ') }
& $b @a 2>&1 | ForEach-Object { "$_" } | Where-Object { $_ -notmatch '^\s*$|^Blender 5|Blender quit|^\d\d:\d\d\.\d+\s+render|^Saved:|^ Time:|System.Management|CategoryInfo|FullyQualified|^\s*\+ |^At C:' }
"exit $LASTEXITCODE"
