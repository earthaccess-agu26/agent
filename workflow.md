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

Automate Sentinel-2 IAV class mapping in Google Earth Engine using the existing reflectance mosaic workflow and the trained R random forest. Apply the cloud and bad-pixel mask, compute MCARI, MNDWI, NDMI, and VARI on the resampled mosaic, and classify using those indices plus B2, B3, B4, B5, B11, and B12. Start with one dated mosaic to verify preprocessing and prediction before automating scene selection.

## Agent and tools

Codex desktop and Git on Windows. The Earthaccess Windows installer reported that inference verification passed for Codex.

## Milestones

_Append short, factual entries below. Include only the fields that are relevant._

### YYYY-MM-DD HH:MM — Short milestone title

- **Task:** What the agent was trying to accomplish.
- **Resources:** Relevant datasets, dataset identifiers, NASA services, APIs, tools, and libraries.
- **Outcome:** Successful, partially successful, failed, or blocked.
- **Evidence:** Relevant output, artifact path, result identifier, or other verifiable evidence.
- **Human involvement:** Important participant decisions, corrections, or interventions.

### 2026-12-09 — Drafted the masked Sentinel-2 mosaic

- **Task:** Adapt the existing Earth Engine reflectance workflow for in-place classification and a single final map export.
- **Outcome:** Drafted the resampled, scaled, and Cloud Score+ masked mosaic for the 2026-11-04 reference date. JavaScript syntax passed locally. Earth Engine execution, index calculations, and model inference remain pending.
- **Evidence:** `work/sentinel2_mosaic.js`.
- **Human involvement:** The participant supplied the working mosaic script, identified repeated intermediate exports as a bottleneck, and specified that usable pixels must meet both SCL 4–7 and Cloud Score+ `cs >= 0.60`. The draft applies both checks per tile before mosaicking.
- **Testing area:** The participant supplied a smaller lon/lat rectangle for testing. The draft uses it for scene filtering and mosaic clipping, with a switch to restore the full boundary.

### 2026-12-09 — Ported the R index formulas

- **Outcome:** Added MCARI, MNDWI, NDMI, and VARI after mosaicking and scaling. The code uses B8A for NDMI and replaces exact zero denominators with 0.0001, matching the supplied R functions. The ten predictor bands are selected in model order. Earth Engine execution and model inference remain pending.
- **Evidence:** `work/sentinel2_mosaic.js` and the participant's `index_functions.R`.

### 2026-12-09 — Converted the fitted R forest to tree text

- **Outcome:** The saved `rf2` classification forest contains 250 fitted trees and ten numeric predictors matching the mosaic stack. Exported the tree rules to a local CSV outside Git and connected a configurable tree table to the Earth Engine script. Asset ingestion and comparison against R predictions remain pending.
- **Evidence:** `work/export_rf_trees.R` and `work/sentinel2_mosaic.js`.
- **Human involvement:** The participant provided the uploaded Earth Engine table asset ID. The script now references it and requests a small classification sample in test mode. No image export is enabled.

### 2026-12-09 — Previewed the class map in Earth Engine

- **Outcome:** The participant reported that the class map rendered for the small test area. Agreement with R predictions remains unverified.
- **Human involvement:** The participant supplied the seven class colors used in the preview.
