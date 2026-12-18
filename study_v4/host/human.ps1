# human.ps1 - one human or mixed session (RQ4). Reverts golden-v4, boots, starts the lab site,
# shows the command to paste in the VM terminal, then collects and copies the evidence when you press Enter.
# Usage:  powershell -ExecutionPolicy Bypass -File human.ps1 MX01
param([Parameter(Mandatory=$true)][string]$Run)
$ErrorActionPreference = "Stop"
$vmrun = "C:\Program Files (x86)\VMware\VMware Workstation\vmrun.exe"
$vmx   = (Get-ChildItem D:\hva-lab -Filter *.vmx | Select-Object -First 1).FullName
$vm    = "analyst@192.168.88.141"
$dest  = "D:\hva-lab\hva-evidence-v4"; New-Item -ItemType Directory -Force $dest | Out-Null
$here  = Split-Path -Parent $MyInvocation.MyCommand.Path | Split-Path -Parent
$j = Get-Content "$here\schedule_v4.json" -Raw | ConvertFrom-Json
$s = @($j.human_sessions) + @($j.pilot_sessions) | Where-Object { $_.run -eq $Run }
if (-not $s) { throw "$Run is not in the schedule" }
if ($s.type -eq "human") { $cmd = "cd ~/hva/scripts && ~/hva/venv/bin/python run_human.py $Run --participant $($s.participant)" }
else { $cmd = "cd ~/hva/scripts && ~/hva/venv/bin/python run_mixed.py $Run --order $($s.order) --handoff $($s.handoff_after_task) --participant $($s.participant)" }
function Wait-VM { for ($i=0; $i -lt 90; $i++) { $r = ssh -o ConnectTimeout=3 -o BatchMode=yes $vm "echo up" 2>$null; if ($r -eq "up") { Start-Sleep 20; return }; Start-Sleep 3 }; throw "VM did not come up" }
& $vmrun -T ws revertToSnapshot $vmx golden-v4
& $vmrun -T ws start $vmx gui
Wait-VM
ssh $vm "cd ~/hva/scripts && (setsid nohup ~/hva/venv/bin/python lab_site.py > /dev/null 2>&1 < /dev/null &) ; sleep 4"
Set-Clipboard -Value $cmd
Write-Host "`nReady. In the VM: open a terminal and paste (Ctrl+Shift+V) - it is already copied:" -ForegroundColor Green
Write-Host "   $cmd`n"
Read-Host "When the session is completely finished, press Enter HERE"
ssh $vm "cd ~/hva/scripts && ~/hva/venv/bin/python collect.py $Run && tar czf ~/hva/$Run.tgz -C ~/hva evidence"
$vmHash = (ssh $vm "sha256sum ~/hva/$Run.tgz").Split(" ")[0].ToUpper()
scp "${vm}:~/hva/$Run.tgz" "$dest\"
$hostHash = (Get-FileHash "$dest\$Run.tgz").Hash
if ($hostHash -ne $vmHash) { Write-Host "HASH MISMATCH - tell Claude" -ForegroundColor Red; exit 1 }
"$((Get-Date).ToUniversalTime().ToString('o'))  $Run.tgz  $hostHash" | Add-Content "$dest\hashes_v4.txt"
Write-Host "$Run saved and verified: $hostHash" -ForegroundColor Green
