# HVA lab record (hva-lab)
Recorded 2026-12-03 18:35 UTC
Host: Windows 11 Pro build 26300, 32 GB RAM; VMware Workstation 17 Pro 17.6.4 build-24832109
VM: hva-lab, 4 vCPU, 8 GB RAM, 80 GB single-file vmdk (D:\hva-lab), NAT; 3D accel off; shared folders off; VMware Tools host time sync off; copy/paste + drag/drop on; open-vm-tools
Install media: kali-linux-2025.4-installer-amd64.iso SHA-256 3b4a3a9f5fb6532635800d3eda94414fb69a44165af6db6fa39c0bdae750c266 (matches vendor SHA256SUMS)
Installer choices: Xfce only, top10 + default tool sets UNticked; guided partitioning, single partition; hostname hva-lab, user analyst
Post-install: apt full-upgrade once -> Kali 2026.4, kernel 7.2.15+kali-amd64; apt: plaso sqlitebrowser openssh-server python3.14-venv open-vm-tools-desktop (sqlite3 pending)
Time: UTC, NTP active, synchronized
Python 3.14.10 venv; playwright 1.65.3; browser-use 1.0.9 (exact match to dev box requirements.lock, installed offline from wheels)
Browser: Google Chrome for Testing 159.0.8154.6 (Playwright chromium-1255), copied from dev box; Playwright warns "OS not officially supported; fallback ubuntu24.04 build"
Plaso: log2timeline 20260119
Script hashes: collect e47d09d2…, common 6b68d505…, decode_history 6cecdd74…, lab_site 03f8b698…, run_agent c3d64964…, run_human 40ed0705…, tasks.json ee3aebe8…
