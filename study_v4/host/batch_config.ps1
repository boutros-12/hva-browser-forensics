# batch_config.ps1 - RQ3 runs, fully automatic. For every run: revert golden-v4, boot, start the lab site,
# run the agent, collect, copy the archive to the host and check its SHA-256.
# Usage:  powershell -ExecutionPolicy Bypass -File batch_config.ps1            (all 20 runs, schedule order)
#         powershell -ExecutionPolicy Bypass -File batch_config.ps1 CH01 CC03  (only these)
param([string[]]$Runs)
$ErrorActionPreference = "Stop"
$vmrun = "C:\Program Files (x86)\VMware\VMware Workstation\vmrun.exe"
$vmx   = (Get-ChildItem D:\hva-lab -Filter *.vmx | Select-Object -First 1).FullName
$vm    = "analyst@192.168.88.141"
$dest  = "D:\hva-lab\hva-evidence-v4"; New-Item -ItemType Directory -Force $dest | Out-Null
$here  = Split-Path -Parent $MyInvocation.MyCommand.Path | Split-Path -Parent
$sched = Get-Content "$here\schedule_v4.json" -Raw | ConvertFrom-Json
if (-not $Runs) { $Runs = $sched.config_runs | ForEach-Object { $_.run } }
function Wait-VM { for ($i=0; $i -lt 90; $i++) { $r = ssh -o ConnectTimeout=3 -o BatchMode=yes $vm "echo up" 2>$null; if ($r -eq "up") { Start-Sleep 20; return }; Start-Sleep 3 }; throw "VM did not come up" }
foreach ($r in $Runs) {
  $cfg = (@($sched.config_runs) + @($sched.pilot_runs) | Where-Object { $_.run -eq $r }).config
  if (-not $cfg) { throw "$r is not in the schedule" }
  if (Test-Path "$dest\$r.tgz") { Write-Host "$r already done - skipping"; continue }
  Write-Host "=== $r ($cfg) $((Get-Date).ToString('HH:mm:ss')) ===" -ForegroundColor Cyan
  & $vmrun -T ws revertToSnapshot $vmx golden-v4
  & $vmrun -T ws start $vmx gui
  Wait-VM
  ssh $vm "cd ~/hva/scripts && (setsid nohup ~/hva/venv/bin/python lab_site.py > /dev/null 2>&1 < /dev/null &) ; sleep 4"
  ssh $vm "cd ~/hva/scripts && export DISPLAY=:0 XAUTHORITY=/home/analyst/.Xauthority && ~/hva/venv/bin/python run_config.py $r --config $cfg > ~/hva/runs/${r}_console.log 2>&1; tail -2 ~/hva/runs/${r}_console.log; ~/hva/venv/bin/python collect.py $r && cp ~/hva/runs/${r}_console.log ~/hva/evidence/$r/ && tar czf ~/hva/$r.tgz -C ~/hva evidence"
  $vmHash = (ssh $vm "sha256sum ~/hva/$r.tgz").Split(" ")[0].ToUpper()
  scp "${vm}:~/hva/$r.tgz" "$dest\"
  $hostHash = (Get-FileHash "$dest\$r.tgz").Hash
  if ($hostHash -ne $vmHash) { Write-Host "HASH MISMATCH for $r - stopping" -ForegroundColor Red; exit 1 }
  "$((Get-Date).ToUniversalTime().ToString('o'))  $r.tgz  $hostHash" | Add-Content "$dest\hashes_v4.txt"
  Write-Host "   $r OK  $hostHash" -ForegroundColor Green
}
& $vmrun -T ws revertToSnapshot $vmx golden-v4
Write-Host "All requested runs finished." -ForegroundColor Green
