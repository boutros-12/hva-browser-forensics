# next.ps1 - copy a finished run out of hva-lab, verify its hash, revert to golden-v3 and boot the VM.
# Usage (PowerShell):  D:\hva-lab\next.ps1 A08
param([Parameter(Mandatory=$true)][string]$Run)
$ErrorActionPreference = "Stop"
$vmrun = "C:\Program Files (x86)\VMware\VMware Workstation\vmrun.exe"
$vmx   = (Get-ChildItem D:\hva-lab -Filter *.vmx | Select-Object -First 1).FullName
$dest  = "D:\hva-lab\hva-evidence"
New-Item -ItemType Directory -Force $dest | Out-Null

Write-Host "1) Copying $Run.tgz out of the VM..."
$vmHash = (ssh analyst@192.168.88.141 "sha256sum ~/hva/$Run.tgz").Split(" ")[0].ToUpper()
scp "analyst@192.168.88.141:~/hva/$Run.tgz" "$dest\"
$hostHash = (Get-FileHash "$dest\$Run.tgz").Hash
if ($hostHash -ne $vmHash) { Write-Host "HASH MISMATCH - NOT reverting. VM: $vmHash  Host: $hostHash" -ForegroundColor Red; exit 1 }
"$((Get-Date).ToUniversalTime().ToString('o'))  $Run.tgz  $hostHash" | Add-Content "$dest\hashes.txt"
Write-Host "   OK  $hostHash" -ForegroundColor Green

Write-Host "2) Reverting to golden-v3..."
& $vmrun -T ws revertToSnapshot $vmx golden-v3
Write-Host "3) Starting the VM..."
& $vmrun -T ws start $vmx gui
Write-Host "Done. Wait for the desktop, then tell Claude: go" -ForegroundColor Green
