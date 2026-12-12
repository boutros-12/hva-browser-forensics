# Distinguishing Human and Agent Actions in Browser Forensics

Code, data and results for the paper *"Distinguishing Human and Agent Actions in Browser Forensics: A Controlled Study of Chromium Artifacts"* by Elie Nasr and Boutros Al Laham (American University of Science and Technology, Beirut).

The study runs the same 11 tasks in Chromium three ways: a Playwright script (S01–S10), the browser-use LLM agent (A01–A10) and a human (H01–H03). It then checks what the browser's artifacts show. Fourteen profiles were collected a second time after their history was deleted.

## What is here

| Folder | Contents |
|---|---|
| `parser/hva_parser.py` | Reads a Chromium profile and writes a Plaso-compatible timeline (`l2tcsv`), a JSON-lines timeline and `attribution.json` with per-visit labels and a session verdict |
| `lab/scripts/` | Lab website, task cards, Playwright and browser-use runners, human runner, collector and deletion helper (protocol v1.0, script set v3) |
| `lab/requirements.lock` | Exact Python packages used in the lab VM |
| `lab/next.ps1` | Host-side script: copy a run's archive, check its hash, revert the VM |
| `analysis/` | Scripts that compute every number and figure in the paper |
| `results/` | `results.json`, `visits_all_runs.csv` and the parser output for every run (`parser_output.zip`) |
| `validation/` | Autopsy 4.23.1 export and the Plaso comparison for run A08 |
| `figures/` | Figures used in the paper |
| `records/` | Run log, lab record, run schedule, pilot notes and the host-side transfer log of archive hashes |

The raw evidence archives (23 `.tgz` files, about 460 MB) are attached to the v1.0 release, together with `SHA256SUMS`. Check them with `sha256sum -c SHA256SUMS`.

## Running the parser

```bash
python3 parser/hva_parser.py /path/to/profile/Default out_dir
```

It uses only the Python standard library. Always work on a copy of the profile, never the original.

## Lab setup (short version)

- VMware Workstation 17.6.4, Kali 2026.4 guest (4 vCPU, 8 GB RAM, UTC, NTP on)
- Python 3.14.10 venv with `pip install -r lab/requirements.lock`
- Chrome for Testing 159.0.8154.6 (`playwright install chromium`, build chromium-1255)
- Plaso 20260119, SQLite 3.54.1
- The agent runner reads `ANTHROPIC_API_KEY` from `~/hva/.env` (not included)

Each run starts from the same reverted snapshot. Full steps are in `records/lab_record.md`, and the acquisition checklist is in the paper's appendix.

## Notes

- The human condition is one participant (the second author) doing three runs. Don't generalize the human numbers.
- The browser-use agent is non-deterministic, so a rerun should give similar distributions, not identical actions.
- `labuser / Lab-Pass-2026` is the lab website's test account. It is not a real credential.

## License

MIT
