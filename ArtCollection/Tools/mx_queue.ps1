# mx_queue.ps1 : several long jobs one after another, each a "script|arguments" pair; one failing does not stop the rest
param([string[]]$jobs)
foreach($j in $jobs){
  $f,$a = $j -split '\|',2
  $t = Get-Date
  $out = if($f -like '*.ps1'){ $p = $a -split ' '; & "$PSScriptRoot\$f" @p } else { & "$PSScriptRoot\run.ps1" $f $a }
  $out | Where-Object { $_ -notmatch '^SHELL|^   |^Info: Baking' }
  "JOB $j : $([int]((Get-Date)-$t).TotalSeconds) s"
}
