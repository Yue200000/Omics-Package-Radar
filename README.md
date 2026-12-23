# Omics Package Radar

**RC18 · R / Python / RStudio prerequisite setup** · [安装与排错 / Setup and diagnostics](TROUBLESHOOTING.md) · [验证 R 启动 / Check R startup](Check-R.R)

**An installable, agent-compatible R environment manager for omics and biomedical research.**

Omics Package Radar locates R installations, builds isolated R package libraries, checks software updates, discovers new packages and papers, and schedules recurring maintenance on the user's own computer. It works as a standalone command-line utility and as an Agent Skill for compatible assistants.

## Features
- R runtime inventory: executable path, version, R_HOME, platform, system and user library paths; explicit runtime selection.
- R runtime release check against official CRAN. Explicit OS-package-manager installation/upgrade, where supported.
- 450 retained seed candidates across 17 domains, a dynamically expanded research catalog spanning complete Bioconductor indexes and 22 relevant CRAN Task Views, and a separate comprehensive official CRAN/Bioconductor registry, including proteomics and Olink, transcriptomics, metabolomics, spatial and single-cell, genomics, multi-omics, biostatistics and machine learning.
- RC16 excludes 84 RC15 audit failures/unavailable candidates by owner request (77 unavailable, 7 failed). See [historical exclusion record](references/excluded-packages.csv). The 450 retained seeds passed RC15 on its Ubuntu audit runner; RC16 is re-tested, not assumed passed. The full official registry remains metadata-only; removed candidates cannot re-enter automatic research catalog selection. The four selected domains now contain 127 candidates.
- Bilingual graphical category selection, global or project-isolated installation, preview mode and skill-only installation; terminal fallback.
- Profiles: minimal `starter`, `core`, category-based, and `all` (curated candidates and official CRAN Omics Task View).
- CRAN/Bioconductor-compatible installation, per-generation package-version manifest and namespace health check, guarded promotion, rollback and R-minor-version migration.
- Weekly updates of **the research catalog, full official registry and already-installed packages**, plus R release checks and GitHub/Europe PMC surveillance.
- Agent Skills-compatible `SKILL.md`, no LLM API key required for the CLI.

## Supported environments
| OS | R installation helper | Scheduler |
|---|---|---|
| Windows 10/11 with supported R builds | winget, or the official CRAN R installer | Task Scheduler |
| macOS with supported R builds | Homebrew, or official CRAN framework installer | LaunchAgent |
| Linux with supported R builds | apt/dnf, or official distro/CRAN instructions | user systemd timer or cron |

You need Python 3.9+, network access to package repositories, and a supported R/Bioconductor release. A package may require a compiler, system library, vendor software, license or administrator permissions. No installer can guarantee that every R package runs on every OS/architecture or obsolete R version. Omics Package Radar detects and reports unmet prerequisites rather than silently marking setup successful.

## Install

**Already have R?** Radar automatically finds it on the computer running the installer. For optional troubleshooting without installing anything, double-click `detect-r.cmd` (Windows) or run `sh detect-r.sh` (macOS/Linux). A remote ChatGPT or CI environment cannot inspect your local computer's R unless connected to that device. Use the local launcher, not cloud R detection, for local installation.


1. Clone the [public repository](https://github.com/Yue200000/Omics-Package-Radar) or download its source archive, extract it, and keep the extracted files together.

   ```bash
   git clone https://github.com/Yue200000/Omics-Package-Radar.git
   cd Omics-Package-Radar
   ```
2. **Windows:** double-click `install.cmd`, or run `powershell -NoProfile -File .\install.ps1`.
3. **macOS/Linux:** open a terminal in the extracted folder and run `sh install.sh`.
4. The installer opens an interactive graphical selection screen on a desktop (terminal menu if Tk is unavailable). R is detected automatically after confirmation, not as a separate step. The default is shared local R; no folder is requested. Only explicitly selecting project isolation shows the project folder controls. Choose optional categories, installation mode and weekly update policy, then preview and confirm. Category CSV files are in [references/categories](references/categories/). The installer locates R. If R is missing and a supported package manager is detected, it asks before installing system-level R. Otherwise it points you to [official CRAN downloads](https://cran.r-project.org/). Windows setup can prompt to install Python using winget if needed.
5. The installer copies a local runner into `~/.omics-package-radar/runtime`, registers a skill under `~/.agents/skills/omics-package-radar` (and detects Claude Code's directory if present), refreshes the official directory, builds the selected R package library or the starter profile and enables the weekly job. It reports **ready only after the final checks succeed**.

### Installation scope and category filtering

Use `python scripts/bootstrap.py --gui` to open the graphical menu explicitly, or `python scripts/bootstrap.py --interactive` for the text menu. No installation starts until confirmation. For noninteractive scripting, provide explicit flags.

Run from the downloaded repository. The Python commands work on Windows, macOS and Linux (use `py -3` or `python3` if needed). The shell and Windows launchers also pass these options through.

| Install mode | Command | Result |
|---|---|---|
| Global (default) | `python scripts/bootstrap.py --global` | User-level skill, managed library, and weekly maintenance |
| Project-local | `python scripts/bootstrap.py --project "/path/to/project"` | Project-local skill, runtime, catalog, and R library |
| Selected categories | `python scripts/bootstrap.py --categories single-cell,variant-calling` | Install only selected category seeds and their required dependencies |
| Project + category | `python scripts/bootstrap.py --project "/path/to/project" --categories proteomics` | Independent project proteomics environment |
| Skill only | `python scripts/bootstrap.py --project "/path/to/project" --skill-only` | Copy the skill and local CLI, without R setup, catalog requests, installation or new scheduler |
| Preview | `python scripts/bootstrap.py --project "/path/to/project" --categories single-cell --dry-run` | Print planned scope, packages and paths; no writes |
| List categories | `python scripts/bootstrap.py --list-categories` | Show available category IDs and seed counts, without R |

A project directory must already exist. Scoped state lives in `PROJECT/.omics-package-radar/`; agent instructions go into `PROJECT/.agents/skills/omics-package-radar/` (Codex) or `PROJECT/.claude/skills/omics-package-radar/` (Claude Code, use `--agent both` for both). No modification is made to your global R library, project `.Rprofile`, existing `renv` environment or root `.gitignore`. A project-state-local ignore file excludes generated libraries from Git. The project user's R interpreter may be shared; only package libraries and management state are isolated.

After project installation, commands run from the project directory automatically select its managed state. Use `--project PATH`, `--global` or `--state PATH` before CLI subcommands for explicit scope. Project skill instructions also bind to the local state when invoked from outside that project. If you move a project, rerun setup to repair absolute runner/library paths and reschedule maintenance.

Global installation enables weekly package updates by default. **Project installs default to weekly catalog discovery only**, preserving research reproducibility; pass `--auto-update` explicitly to allow weekly package changes in that project. `--no-schedule` prevents new registration (remove an existing job separately with `unschedule`). Each state has a distinct task ID. Category installs may need shared R dependencies and do not remove previously installed packages.

```bash
python scripts/bootstrap.py --global --categories proteomics --agent both --day Monday --hour 8
python scripts/bootstrap.py --project "/path/to/project" --categories single-cell,variant-calling --auto-update
python scripts/bootstrap.py --project "/path/to/project" --profile none --package OlinkAnalyze
python scripts/bootstrap.py --profile all
python scripts/bootstrap.py --rscript "/absolute/path/to/Rscript" --agent none
```

The `all` profile can take many hours and substantial disk space. A failed stage leaves the previous library intact; unresolved or unavailable packages are listed. Start with `starter`, then install relevant domain profiles. `--no-packages` and `--no-schedule` intentionally disable setup steps; they do not prove those capabilities are ready.

### Activate R packages in RStudio

```r
source("~/.omics-package-radar/activate.R")
.libPaths()
```

For a project install, open RStudio in the project directory and run `source(".omics-package-radar/activate.R")` instead. On Windows, R’s home directory can differ from Python’s user home. Use the exact absolute activation path printed by the installer if this example does not resolve. Check the RStudio interpreter using `R.home()`, `R.version.string` and `.libPaths()`. Global activation adds the tested library ahead of existing libraries. Project activation uses only the managed project library and R's base/recommended library for that session; it does not change installed files elsewhere and refuses to replace an active renv environment. To lock a manuscript analysis, create a project-local `renv` environment and record a lockfile; do not rely on an automatically updated library for reproducibility.

For a normal shared installation, Radar registers its validated version-specific library in the detected R user startup profile, preserving existing contents and a backup. Restart R/RStudio to use it automatically. Radar does not overwrite system R packages or existing user packages. Project startup files, frozen renv projects and custom `R_PROFILE_USER` settings are not modified; if automatic registration is unavailable use the printed `activate.R` path. Use `--no-r-startup` to opt out.

## CLI reference

From the repository folder (or use `~/.omics-package-radar/runtime/scripts/manage.py` after installation):

```bash
python scripts/manage.py doctor
python scripts/manage.py r-info
python scripts/manage.py r-update
python scripts/manage.py list
python scripts/manage.py list --query Olink
python scripts/manage.py list --registry --query Seurat
python scripts/manage.py catalog
python scripts/manage.py plan --profile proteomics
python scripts/manage.py install --profile proteomics,biomarker_ml
python scripts/manage.py install --profile none --package OlinkAnalyze
python scripts/manage.py check
python scripts/manage.py update
python scripts/manage.py rollback
python scripts/manage.py weekly --apply-updates
python scripts/manage.py schedule
python scripts/manage.py schedule-status
python scripts/manage.py schedule-test
python scripts/manage.py unschedule
```

Use a global option before the command to choose a different state or Rscript:

```bash
python scripts/manage.py --project "/path/to/project" doctor
python scripts/manage.py --global doctor
python scripts/manage.py --rscript "/path/to/Rscript" r-select
python scripts/manage.py --state "/path/to/my-state" doctor
```

### R version updates and migration

`r-info` prints all detected Rscript paths, versions, R_HOME and library paths. `r-update` checks the newest stable official R release; a distro package manager may lag behind it. The weekly task also performs this check. **R itself is not upgraded unattended**, because upgrading an interpreter can invalidate Bioconductor releases and compiled packages.

An explicit command previews or applies an OS-level change:
```bash
python scripts/manage.py r-install --manager winget --apply
python scripts/manage.py r-update --manager winget --apply
# macOS: --manager brew; Linux: --manager apt or dnf
```

Use only the manager that actually owns the selected R installation. Manual CRAN installation may be preferable when keeping several R versions. After upgrading, re-run `r-info`. If R's minor version changed, rebuild the previous package list:
```bash
python scripts/manage.py --rscript "/path/to/new/Rscript" migrate
```
Migration installs into a new R-version-specific library. It does not copy compiled binaries across R minor versions. The old library is retained; OS package managers might remove/replace the old R executable, so its availability is not guaranteed. Unavailable packages block migration unless the user deliberately allows partial migration after reviewing the report.

## Weekly maintenance

Default: **Monday at 08:00, local computer time**. The user-scoped job survives closing the original terminal. The computer must be running and connected; missed runs depend on the OS scheduler's behavior.

1. Refresh official CRAN/Bioconductor indexes and the Omics Task View.
2. Find recently updated R repositories and relevant recent papers through GitHub and Europe PMC metadata.
3. Record new registry items, release changes and candidate research leads. Inspect up to 30 unreviewed GitHub DESCRIPTION files per run as metadata only.
4. Check R's latest stable release.
5. If primary official metadata refresh succeeded, clone the existing managed package library, install compatible updates, test namespaces, preserve a manifest and atomically promote only a passing generation.
6. Retain the previous generation for rollback. New GitHub-only or literature-derived packages require review and explicit installation; they are never executed merely because they were discovered.

Use `schedule --discover-only` for directory updates without package changes. `schedule-status` verifies the actual registration. Run `schedule-test` to create a temporary native timed task that writes a harmless local marker, verifies a real trigger and removes itself; it does not change the weekly job. Remove the job with `unschedule`. The current state contains scheduler configuration and reports. On Windows and systemd, also inspect native scheduler logs; macOS/cron output is written to weekly.log.

## Reference coverage audit

The `references/bioskills-benchmark.csv` audit samples 73 R package names from the [GPTomics/bioSkills](https://github.com/GPTomics/bioSkills) primary-tool tables. The previous research catalog contained 57/73; 7 additional names were found in the complete official registry and 9 were not confirmed by exact registry-name matching. All 73 now have explicit seed entries (36 added); unresolved entries remain review-required candidates, not automatically trusted GitHub installs. The source project documents workflows (not an equivalent R package count); this project manages software and reproducible environments. Individual package loading is separate from index coverage.

## Evidence, outputs and security

- `references/catalog-seed.csv`: curated starter candidate directory; not an installation-certified catalog.
- `catalog.csv`: research-oriented candidates from the seed, all Bioconductor indexes, Omics and 21 related CRAN task views.
- `registry.csv`: complete official registry entries including dependency metadata; unrelated CRAN packages are not counted as research recommendations.
- `catalog-refresh.json`, `research-leads.json`: actual counts by source, update status and review leads. The [weekly public catalog workflow](https://github.com/Yue200000/Omics-Package-Radar/actions) publishes successful snapshots to `catalog/current/`.
- `r-release.json`, `r-selected.json`, `doctor.json`, `weekly-last-run.json`: runtime/update reports.
- `libraries/R-X.Y/<generation>`, `current-library.txt`, `promoted.json`, `reports/`: managed library, versions, checks and history.
- `references/sources.md`: official registries and research anchors.

Only package-search metadata is sent to discovery services. Do not put clinical data in installation commands. A local GitHub token is optional for API limits and is never printed. Official repositories are preferred; arbitrary code from recently discovered repositories or articles is not automatically executed. No automatic self-replacement of this installer or OS-level R runtime.

## Validation

Run `python scripts/test_smoke.py` for offline tests. GitHub Actions is configured to run Python tests on Windows, macOS and Linux, install R, and exercise an actual starter CRAN/Bioconductor installation and health check, and run a real one-shot native scheduler test. See the [CI runs](https://github.com/Yue200000/Omics-Package-Radar/actions). These workflows must run successfully in the published repository before claiming cross-platform verification; they are not a guarantee of all 450 retained seed candidates. A separate workflow tests priority Olink, differential-expression and single-cell packages; installation/MD5 checks alone do not prove package loading. See [operations.md](references/operations.md) for troubleshooting.

## License

MIT for Omics Package Radar's original source code. R and each third-party package retain their own licenses and terms. Omics Package Radar does not redistribute R or third-party package binaries.
