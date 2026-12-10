# AGU 2026 Workflow and Journal

This file is both a short guide to the hackathon workflow and the participant's working journal. The agent maintains the journal under `AGENTS.md`. Preserve this guide and existing entries, and append new milestones; never rewrite the file from scratch.

This is not the final report. The final report is written separately under `reports/`.

## How this works

### Before you start

1. Fork this repository to your GitHub account, or use **Use this template** to create your own copy.
2. Clone your copy and open the folder in Claude Code, ChatGPT Codex, OpenCode, or Pi.
3. Optional: run `./start` to configure the Earthaccess inference connection and launch your agent. In a Codespace, run `./start` in the terminal.
4. Start working on your scientific question. The agent will fill in the journal sections below as the work develops.

### During the hackathon

- Work normally on your Earthdata question.
- The agent records only meaningful milestones: dataset discovery, data access, preparation, processing, analysis, visualization, interpretation, failures, blockers, and human decisions.
- You do not need to write a diary or continuously evaluate the agent.
- Do not record every prompt, response, shell command, or tool call.

### Data and work directories

- Put downloaded or staged NASA data in `data/`. Raw and staged files are ignored by Git.
- After downloading or staging data, update `data/manifest.tsv` with one row per staged file: relative path, size in bytes, modified time in UTC, and optionally a SHA-256. The manifest is tracked; the data files are not.
- Put notebooks, analysis scripts, small figures, and notes in `work/`. Commit the code and small artifacts; large intermediate outputs are ignored by `work/.gitignore`.
- Review `data/manifest.tsv` before committing. It contains only relative paths and file stats; never add credentials, signed URLs, or private filenames.

### At the end

1. Ask the agent to finalize the workflow report. A universal prompt is:

   > Finalize the AGU workflow report and prepare it for submission to the earthaccess-agu26/reports repository.

2. Review the report for accuracy and privacy.
3. Complete the participant assessment questions at the end of the report.
4. Explicitly approve submission.
5. The agent opens a pull request to `earthaccess-agu26/reports`.
6. Share the pull request URL with the organizers if you wish.

The report will be visible to people with access to the central repository. Remove or redact anything you do not want to share before approving. The agent must not submit without explicit approval, and it must not merge the pull request automatically.

Submission uses the GitHub CLI (`gh`). If it is not installed, not signed in, or your account lacks access to the central repository, the agent will explain the issue and give you the report file for manual submission.

### Platform notes

- **Claude Code:** reads `CLAUDE.md`, which imports `AGENTS.md`, and discovers the skill in `.claude/skills/`. Use your installed version's skill mechanism.
- **ChatGPT Codex:** reads `AGENTS.md` and can follow `.agents/skills/workflow-postmortem/SKILL.md` directly.
- **OpenCode:** reads `AGENTS.md` and discovers `.agents/skills/`. Mention `@workflow-postmortem` in a prompt to load the skill.
- **Pi:** reads `AGENTS.md` and discovers `.agents/skills/`. Use `/skill:workflow-postmortem` when skill commands are enabled.

The agents share the same instructions, so the workflow is the same in all four. Skill invocation differs by agent and installed version. If the skill cannot be invoked directly, use the universal prompt above.

Final submission uses `gh` and `git`, which work in PowerShell on Windows and in POSIX shells on macOS and Linux.

## Privacy

Do not record API keys, credentials, tokens, passwords, unnecessary personal information, raw NASA datasets, large data files, or private research data that has not been approved for sharing. Only the approved Markdown report is submitted to the central repository.

---

## Research objective

Determine monthly water-surface height and area of reservoirs in Tennessee during 2025 from SWOT, apply quality filtering, and map the reservoirs.

## Agent and tools

Claude Code (Sonnet 5.5); Python venv `.venv` with earthaccess 1.0.0, geopandas, matplotlib, contextily.

## Milestones

_Append short, factual entries below. Include only the fields that are relevant._

### YYYY-MM-DD HH:MM — Short milestone title

- **Task:** What the agent was trying to accomplish.
- **Resources:** Relevant datasets, dataset identifiers, NASA services, APIs, tools, and libraries.
- **Outcome:** Successful, partially successful, failed, or blocked.
- **Evidence:** Relevant output, artifact path, result identifier, or other verifiable evidence.
- **Human involvement:** Important participant decisions, corrections, or interventions.

### 2026-12-09 — Dataset discovery: SWOT HR Lake Single-Pass (Prior lake)

- **Task:** Find a dataset with reservoir height and area covering Tennessee in 2025.
- **Resources:** `SWOT_L2_HR_LakeSP_D` (C3233944983-POCLOUD) covers all of 2025 (737 Prior-lake granules, ~57 GB for the Tennessee bbox); `SWOT_L2_HR_LakeSP_2.0` ends in May 2025 (183 granules). earthaccess `search_data`.
- **Outcome:** Successful.
- **Evidence:** Granule counts from earthaccess search; files are whole continental passes and cannot be subset spatially.
- **Human involvement:** Participant chose to test with January 2025 first.

### 2026-12-09 — January 2025 test: download, TN extraction, quality filter, map

- **Task:** Download Jan 2025 SWOT Prior-lake granules, extract Tennessee reservoirs, quality filter, aggregate monthly height/area, map.
- **Resources:** `SWOT_L2_HR_LakeSP_D` Prior shapefiles (59 granules, 5.2 GB); Census cb_2023_us_state_20m for the TN boundary; earthaccess, geopandas, matplotlib, contextily. Scripts: `work/download.py`, `work/extract.py`, `work/analyze.py`.
- **Outcome:** Successful for January. 288 reservoir observations (28 GRanD reservoirs) in TN; 159 kept after filter (quality_f<=1, partial_f==0, valid wse, dark_frac<=0.5, 10-60 km cross-track, not ice-covered, wse_u<1 m); 18 reservoirs in the monthly table.
- **Evidence:** `work/outputs/tn_reservoir_monthly_2025.csv`, `work/outputs/tn_reservoirs_map_2025-01.png`; `data/manifest.tsv` updated.
- **Human involvement:** Participant chose the one-month test before the full-year download.

### 2026-12-09 — Fix: reservoirs are split into many lake units

- **Task:** Correct first aggregation, which took medians of per-unit fragments, so Kentucky Lake and Lake Barkley looked tiny.
- **Resources:** Prior-lake fields `p_res_id`, `lake_id`, `p_ref_area`.
- **Outcome:** Fixed. Now unit-month medians are summed per reservoir (area) and area-weighted (height), with a `coverage` column (observed share of prior area). Kentucky Lake ~505 km², Lake Barkley ~171 km² in Jan 2025. Reservoirs with low coverage (e.g. Chickamauga 0.01, Old Hickory 0.002) have underestimated area.
- **Evidence:** `work/outputs/tn_reservoir_monthly_2025.csv`.
- **Human involvement:** None.

### 2026-12-09 — Scope narrowed to January 2025; added ICESat-2 ATL13

- **Task:** Participant limited the study to January 2025 for both SWOT and ICESat-2. Download ATL13 for Tennessee, quality filter, summarize per reservoir, compare with SWOT, combined map.
- **Resources:** ATL13 V007 (23 granules, 2.3 GB, earthaccess); h5py; reservoirs identified by spatial join of ATL13 segments to the January SWOT prior-lake outlines (100 m buffer). Scripts: `work/download_atl13.py`, `work/extract_atl13.py`, `work/combine.py`.
- **Outcome:** Partially successful. 2359 ATL13 segments fall in SWOT reservoir outlines (9 reservoirs); 1829 kept (valid ht_ortho, stdev_water_surf<1 m, qf_lseg_length==0, qf_stdev_lseg==0). Only 2 reservoirs (Hollow, Cherokee) have both quality-filtered SWOT and ICESat-2 heights; ICESat-2 minus SWOT = -0.52 m and -0.32 m. ATL13 has no area, so area is SWOT-only. The ATL13 filter is a documented choice, not a validated NASA recommendation.
- **Evidence:** `work/outputs/tn_reservoir_2025-01_swot_icesat2.csv`, `work/outputs/tn_reservoirs_map_2025-01_swot_icesat2.png`.
- **Human involvement:** Participant directed January-only scope for both datasets.

### 2026-12-09 — Relaxed SWOT height filter for ICESat-2 comparison

- **Task:** Expand SWOT/ICESat-2 overlap by relaxing the SWOT height filter (height only): quality_f<=2 and partial coverage allowed; other criteria unchanged. Area stays on the strict filter.
- **Resources:** `work/combine.py` (adds `swot_wse_relaxed_m`, `swot_ht_best_m` = strict if available, else relaxed).
- **Outcome:** Successful. Relaxed filter keeps 206 of 288 SWOT obs (27 reservoirs vs 18 strict). All 9 ICESat-2 reservoirs now have a SWOT height; ICESat-2 minus SWOT ranges -1.13 to +0.09 m (median -0.32 m, mean -0.39 m). Douglas Lake is the largest offset (-1.13 m). 7 of 9 comparisons rely on relaxed SWOT heights that include partially observed lakes.
- **Evidence:** `work/outputs/tn_reservoir_2025-01_swot_icesat2.csv`, `work/outputs/tn_reservoirs_map_2025-01_swot_icesat2.png`.
- **Human involvement:** Participant requested the relaxed filter.

### 2026-12-09 — Map: relaxed-only SWOT reservoirs added

- **Task:** Show the 9 reservoirs that have a SWOT height only under the relaxed filter on the combined map.
- **Resources:** `work/combine.py`.
- **Outcome:** Successful. Diamonds (fixed size, coloured by relaxed height, no area) are added to the January map alongside strict circles and ICESat-2 triangles; legend moved below the map.
- **Evidence:** `work/outputs/tn_reservoirs_map_2025-01_swot_icesat2.png`.
- **Human involvement:** Participant requested the addition.
