# Pre-registration: study extension v4 (RQ1–RQ6)

Written on 2026-12-12, **before** any of the new sessions below were recorded. The framework, the schedule and the
evaluation metrics in this file are fixed. They will not be changed after the new data is seen. Any deviation will be
reported in the paper as a deviation.

## Frozen artifacts

| File | SHA-256 |
|---|---|
| `parser/hva_parser.py` (framework v2.0) | `4de7d2fb72a4e104396cd873b34f092c27663aa86a68f811b57a1560476e0506` |
| `study_v4/schedule_v4.json` (run order, seed 20261212) | `f6d638de2e7078bf8f246b71a82efdfc1e7002de25493d006adc0cfda9236e71` |
| `lab/scripts/SHA256SUMS_scripts.txt` (script set v4) | `e7c6315809e3f7cbf76da7eb383de0a659e00546c9d136117084be32f16a2577` |

Framework v2.0 was designed using only the 23 development sessions (S01–S10, A01–A10, H01–H03). Its rules R1–R5 are
written at the top of `hva_parser.py`.

## Research questions and how each is answered

| RQ | Question | Data | Metric |
|---|---|---|---|
| RQ1 | Which Chromium artifacts provide evidence of manually and programmatically initiated activity? | All sessions | For each artifact: share of human, agent and mixed sessions in which it holds actor-specific evidence |
| RQ2 | How reliably can single navigation events be attributed from transition types and qualifiers? | All pure sessions | Precision, recall and F1 of the FROM_API (agent) and FROM_ADDRESS_BAR (human) rules, overall and per core transition type; share of visits left undetermined |
| RQ3 | How do browser configuration and profile characteristics change the indicators? | 20 new agent runs in 4 configurations (headless, profile reuse, home workspace, CDP attach), 5 each, compared with A01–A10 | Per configuration: FROM_API share, automation download path, bot challenge, omnibox databases; segment-verdict accuracy |
| RQ4 | Can the framework classify unseen sessions, including mixed human–agent sessions? | Held-out set: the 20 RQ3 runs, 4 new human sessions (HU01–HU04) and 10 mixed sessions (MX01–MX10) from 3 participants | Segment-verdict accuracy (agent / human / mixed); per-visit accuracy and macro-F1 against ground truth; undetermined rate; for mixed sessions, the error in seconds between the predicted and the true handoff time |
| RQ5 | Which artifacts survive history deletion, and what can still be concluded? | 14 deletion pairs from the development set | Per artifact: share of profiles where evidence survives; profile verdict before and after deletion |
| RQ6 | How accurately do existing tools recover, represent and interpret automated activity? | Plaso and Hindsight on every profile; Autopsy on A08, H01, one mixed and one CDP-attach session | Visit recovery rate against our parser and ground truth; whether the qualifier is shown; share of agent navigations described as user-typed; timestamp error |

## Ground truth

- Agent runs: every visit inside the run belongs to the agent.
- Human runs: every visit belongs to the participant.
- Mixed runs: each task window has one actor, logged by `run_mixed.py`. A visit inside a window takes that window's actor;
  a visit between windows takes the actor of the window before it.
- Profile-reuse runs: visits older than the run's browser launch come from the seed profile (human run H02).
- Redirect hops are excluded, as in the development study.

## Participants

P01 is the second author. P02 and P03 are volunteers who did not take part in the development study and give
written consent. They follow the same task cards. No personal accounts are used.

## Pilots

XH00, XP00, XW00, XC00 and XM00 test the scripts only. They are excluded from every result, and the framework is not
run on them.
