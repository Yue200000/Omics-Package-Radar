---
name: omics-package-radar
description: Discover, install, locate, validate, update, and maintain R runtimes and reusable CRAN/Bioconductor omics package environments, with weekly GitHub and literature surveillance, isolated libraries, version migration and rollback across Windows, macOS and Linux. Use for R installation/path diagnosis, R version checks, package and dependency maintenance, software discovery, weekly scheduled update tasks, and reproducible omics/bioinformatics workflows.
---

# Omics Package Radar

Use the bundled standalone CLI. The skill is agent-neutral; it never installs software merely by loading this document. Setup on the user's actual computer is required.

## Target computer first — required

- The target is the user's computer where R/RStudio runs, not the cloud assistant, CI runner, disposable container, or other host. Determine whether your execution tools are connected to that target. Unless that connection is verified, do not claim to have detected the user's R or installed anything on their computer.
- Do not require a separate R detection step before package selection or confirmation. Let users choose the package categories and weekly maintenance first. The local installer automatically detects R after confirmation. Only if R cannot be found on the verified target computer, offer a retry, an explicit Rscript path, or authorized R installation.
- In a cloud-only chat, allow package/category selection and confirmation without attempting to detect R. Provide the single local installation command matching the confirmed options: Windows `install.cmd --global --categories proteomics,single_cell --auto-update` (adapt categories and update policy), macOS/Linux `sh install.sh ...`. The user runs it on the target device or a connected local agent executes it. Optional read-only diagnostics (`detect-r.cmd` or `sh detect-r.sh`) are for troubleshooting only, not a required step. Never treat a cloud failure as absence of R on the user's computer.
- Install packages and register weekly maintenance on the same verified target computer only, after confirmation. A hosted CI pass verifies software behavior, not the user's device.

## Locate runtime and inspect configuration

- Run `python scripts/manage.py r-info` to enumerate Rscript paths, R versions, R_HOME, R library paths and selected R runtime. If the device has multiple R installs, ask which to use or prefer the saved selection.
- Run `python scripts/manage.py doctor` to inspect R, Python, package library, scheduler and disk. Use `--rscript /absolute/path/to/Rscript` before the command to specify an interpreter. Run `r-select` with that explicit path to persist the selection.
- If R is missing, provide the official CRAN installer URL. When the user explicitly authorizes installing R, use `r-install --manager winget|brew|apt|dnf --apply` on a supported OS; never assume admin rights or automatically add repositories. If the package manager is unavailable, obtain a suitable local installation first.
- Check stable R releases automatically with `r-update` (read-only by default). For an explicit OS-level upgrade, use `r-update --manager <manager> --apply` after explaining that the OS package manager may replace the old R interpreter.
- After an R minor version change, select the new Rscript and use `migrate`: rebuild the previous package selection into a fresh compatible library (not copying binaries). Never automatically change frozen project environments. Old managed library generations are kept.

## First use

On the target computer run the installer from the repository root: Windows `install.cmd` or `install.ps1`, macOS/Linux `sh install.sh`. Alternatively invoke `python scripts/bootstrap.py --gui` for graphical multi-category selection, or `--interactive` for the text menu. Default to the detected local R shared environment without asking for a directory. Only ask for a project folder when the user explicitly chooses project isolation. Preview and confirm the selected environment; the 17 category manifests are in `references/categories/`. It copies a stable local runner, registers an Agent Skills folder, detects R, refreshes the catalog, installs the minimal starter profile, validates it and registers weekly maintenance. If any step fails, report the exact issue; never declare readiness when final checks fail. Default state is `~/.omics-package-radar`; use `--project PATH` for project-local skill and R library, or `--state PATH` for a custom global instance. Project installs use local state and weekly discovery only unless `--auto-update` is requested. The CLI automatically resolves project-installed skills and the nearest installed project; explicitly set `--project PATH` or `--global` to avoid scope ambiguity. Use `--list-categories`, `--categories single-cell,variant-calling`, `--dry-run` and `--skill-only` on bootstrap for lightweight setup. Skill-only mode does not install or verify R or schedule updates. Never modify another project's environment.

Use `list` for profiles and `catalog` to refresh manually. A broad curated seed has 450 candidates across 17 areas; installation compatibility is resolved against the actual R/Bioconductor version at runtime. The 84 candidates excluded by owner decision after the RC15 audit are recorded in references/excluded-packages.csv and must not be automatically reintroduced by discovery or explicitly selected for installation. This does not uninstall existing packages or suppress required dependencies.

Examples (global options before subcommand):
```bash
python scripts/manage.py r-info
python scripts/manage.py r-update
python scripts/manage.py plan --profile proteomics
python scripts/manage.py install --profile proteomics,biomarker_ml
python scripts/manage.py install --profile none --package OlinkAnalyze
python scripts/manage.py check
python scripts/manage.py update
python scripts/manage.py --rscript /path/to/new/Rscript migrate
python scripts/manage.py rollback
python scripts/manage.py schedule
python scripts/manage.py schedule-status
python scripts/manage.py schedule-test
python scripts/manage.py unschedule
```

Shared installs register the managed library in the detected R user startup profile while retaining existing contents and a backup (unless `--no-r-startup`, custom startup profile, or registration fails). Restart R/RStudio. Project installs do not change R startup files. If automatic activation is unavailable, source the generated absolute activation path printed by bootstrap (normally `~/.omics-package-radar/activate.R`; Windows R home can differ from Python user home) from R or RStudio to prepend the validated library. For manuscripts use separate, project-local renv lockfiles. Do not silently overwrite an existing project library.

## Maintenance and provenance

Use authoritative 22 relevant CRAN Task Views and complete CRAN/Bioconductor indexes, compatible release metadata, GitHub repository metadata and Europe PMC references. Read [sources.md](references/sources.md). Use `weekly --apply-updates` for refresh plus installed package update. Local scheduling defaults to Monday 08:00, Windows Task Scheduler/macOS LaunchAgent/Linux user systemd or cron. The device must be running/connected; registration must be verified. Run `schedule-test` on the actual device to test an independent short native scheduled trigger; do not treat hosted CI as proof of the user’s own scheduler.

Weekly updates discover official packages and research leads; automatically install compatible updates only into staged copies of the user's managed library. On failure keep the current pointer untouched and retain report files. Do not automatically execute GitHub/paper code. Review DESCRIPTION, upstream licensing, release provenance and scientific suitability for GitHub-only packages. Do not print tokens or transmit research data. R binary upgrades require separate user authorization; the weekly job checks for new R releases but never installs the OS-level update unattended.

Use `catalog-refresh.json`, `research-leads.json`, `r-release.json`, `weekly-last-run.json` and per-generation reports to explain what happened. When the latest release is incompatible, retain the previous validated environment. Do not promise all packages will install on all OS/R versions; inspect package availability and system requirements and report unresolved dependencies. See [operations.md](references/operations.md).

## Local compatibility fixes (rc18)

Before reporting success, verify the ordinary startup in a new R process. Look for r-startup.json and the final health report, then run Check-R.R in an ordinary R session. A custom R_PROFILE_USER or a project profile can suppress the shared startup. Keep renv isolation. See TROUBLESHOOTING.md. A Windows binary that loads at the current official binary version can lag the source release; record both versions. For an interrupted first shared installation, recover.py can revalidate the exact selected generation after repairing prerequisites. Never treat a partial report as activation. After recovery, verify scheduling separately.

## Desktop prerequisites
Use install.cmd on Windows, or sh install.sh on Unix. --check-tools only checks Python 3.9+, Rscript and RStudio Desktop. Use --tools-only --install-missing to request missing system tools without touching package libraries or tasks. For package setup, the normal graphical or text installer asks before installing missing tools. Use --no-rstudio for a headless target. Never report success based solely on a package manager exit code. Check the executable paths. A desktop IDE check verifies its executable, not an interactive launch. Explicit package installation requests that already exist in the active managed library reuse it after a full successful namespace check. Updates and migrations remain staged separately.
