# Operating Omics Package Radar

## Commands
- `doctor`: inspect Python/R, R paths, managed state and registered scheduler, fail if essential requirements are missing.
- `r-info`: enumerate Rscript paths and versions, R_HOME, platform, system/user/site library paths.
- `--rscript PATH r-select`: persist an explicit R runtime.
- `r-update`: compare selected runtime to newest stable official R release (read-only).
- `r-install --manager ... --apply`, `r-update --manager ... --apply`: explicit OS package manager installation/update. Confirm ownership of selected installation. These commands do not configure external repositories or blindly elevate privileges.
- `list`: directory size, profiles, active library.
- `catalog`: update evidence index, no package installation.
- `plan --profile starter|core|all|CATEGORY[,CATEGORY]`: preview packages in the selected R/Bioconductor release.
- `install --profile ...`: staged installation in an isolated version-specific library.
- `install --profile none --package PACKAGE`: install one package.
- `check`, `update`: verify all namespaces, stage compatible updates.
- `migrate`: rebuild old package manifest using explicitly selected new R minor version.
- `rollback`: restore prior successful package generation for selected R minor.
- `weekly --apply-updates`: catalog, R release check, managed package updates when source refresh succeeds.
- `schedule`: install user-local job, default Monday 08:00; `--discover-only` skips package upgrades. `schedule-status` verifies; `unschedule` removes only Omics Package Radar's job.
- Global `--state PATH`, `--rscript PATH` precede subcommands.

## Starter profiles and reproducibility

Install minimal starter first to prove the runtime, then choose proteomics, quality_control, pathways_networks, biomarker_ml, clinical_statistics, visualization, multiomics, or other listed category. Olink NPX: OlinkAnalyze, OlinkAnalyzeVignettes, limma, survival, logistf and appropriate regression. Raw instrument data may need DIA-NN/FragPipe/OpenMS or other vendor preprocessing, not automatically installed here.

Use a project-local renv lockfile for stable manuscript analysis. Do not mix automatically updated managed libraries with frozen project lockfiles. The manager stores generations under R minor versions and a separate manifest, and never copies compiled package binaries while migrating to a new R minor.

## Troubleshooting

- R not found: inspect `r-info` and supply the explicit Rscript path. Windows detection includes registry, Program Files and user installations; macOS checks framework and Homebrew; Linux checks standard and /opt/R paths. Nonstandard paths always require explicit `--rscript`.
- Old/incompatible R: check `r-update`. Bioconductor repository release is determined by BiocManager for the selected R version. Current registry version is not proof of local installability.
- Missing Python: get Python 3.9+ from official python.org or OS manager. Windows installer can prompt for Python 3.12 using winget.
- Package install failed: read operation/health CSV and terminal logs. Missing compilers, system libraries, Rtools, Xcode or vendor tools may need manual setup with local permissions. Never bypass source integrity or licenses. For Linux, if the actual namespace error mentions a missing ImageMagick C++ shared library, use the matching official distribution ImageMagick runtime/development package (e.g. Ubuntu 26.04: libmagick++-7.q16-dev; older Ubuntu versions: libmagick++-dev), with user authorization for system-level changes. Do not mix incompatible binary libraries or symlink a different ABI. A missing upstream dependency or unavailable package must stay in the audit as unresolved.
- Broad installation: all curated candidates may require considerable storage and time; start with targeted domains. Old failed stages and previous successful generations remain on disk; delete only after reviewing paths and backups.
- Stale operation.lock: check no active installer process before deleting; do not remove locks blindly.
- Scheduler not registered: use `schedule-status`; check user logon/permissions and native scheduler. Windows: Task Scheduler; macOS: logged-in GUI LaunchAgent; Linux: user systemd or installed cron. The job cannot run while a powered-off machine is unavailable; catch-up is scheduler-specific.
- Network failure: preserve prior catalog; primary official index failure prevents automatic package upgrades. Try later or use an approved mirror/proxy configuration. Never disable SSL certificate validation.
- Version migration: choose new R with explicit path, run `migrate`. Incompatible packages are reported and block full migration; use partial only after review. Package libraries can be rolled back, but OS package managers may not preserve prior R executables.
- Remove scheduler using `unschedule`. Keep or back up `~/.omics-package-radar` and individual agent skill directories until you explicitly decide to delete them.

## State
- catalog.csv, catalog-refresh.json, research-leads.json
- r-release.json, r-selected.json, doctor.json, scheduler.json, weekly-last-run.json
- libraries/R-X.Y/<generation>, current-library.txt, promoted.json, activate.R, reports/
- runtime/: persistent CLI; scheduler uses absolute Python/script paths.
- weekly.log for macOS/cron; native Task Scheduler/systemd journals for other platforms.

Use package-specific integration tests before making scientific claims. A namespace load check is not proof that every exported function works. No private research data is sent to discovery services.
