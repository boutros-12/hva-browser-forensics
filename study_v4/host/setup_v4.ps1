# setup_v4.ps1 - build snapshot golden-v4 = golden-v3 + script set v4 + human seed profile (from H02).
# Run once, from the folder where you unzipped hva_v4 (it must contain scripts\ and SHA256SUMS_scripts.txt).
$ErrorActionPreference = "Stop"
$vmrun = "C:\Program Files (x86)\VMware\VMware Workstation\vmrun.exe"
$vmx   = (Get-ChildItem D:\hva-lab -Filter *.vmx | Select-Object -First 1).FullName
$vm    = "analyst@192.168.88.141"
$here  = Split-Path -Parent $MyInvocation.MyCommand.Path | Split-Path -Parent
function Wait-VM { for ($i=0; $i -lt 90; $i++) { $r = ssh -o ConnectTimeout=3 -o BatchMode=yes $vm "echo up" 2>$null; if ($r -eq "up") { Start-Sleep 20; return }; Start-Sleep 3 }; throw "VM did not come up" }

Write-Host "1) Reverting to golden-v3 and starting..."
& $vmrun -T ws revertToSnapshot $vmx golden-v3
& $vmrun -T ws start $vmx gui
Wait-VM
Write-Host "2) Copying script set v4..."
scp -r "$here\scripts" "${vm}:~/hva/scripts_v4"
ssh $vm "cp ~/hva/scripts_v4/* ~/hva/scripts/ && rm -rf ~/hva/scripts_v4 && cd ~/hva/scripts && sha256sum -c SHA256SUMS_scripts.txt"
if ($LASTEXITCODE -ne 0) { throw "script hash check failed" }
Write-Host "3) Installing the human seed profile from H02.tgz..."
scp "D:\hva-lab\hva-evidence\H02.tgz" "${vm}:~/hva/seed.tgz"
ssh $vm "mkdir -p ~/hva/seed_x ~/hva/seed && tar xzf ~/hva/seed.tgz -C ~/hva/seed_x && mv ~/hva/seed_x/evidence/H02/profile ~/hva/seed/profile && rm -rf ~/hva/seed_x ~/hva/seed.tgz && ls ~/hva/seed/profile"
Write-Host "4) Shutting down and taking snapshot golden-v4..."
& $vmrun -T ws stop $vmx soft
Start-Sleep 10
& $vmrun -T ws snapshot $vmx golden-v4
Write-Host "Done: golden-v4 created." -ForegroundColor Green
