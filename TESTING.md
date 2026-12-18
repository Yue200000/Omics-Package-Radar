# Release candidate test status

## Completed locally (2026-12-18)
- Python source compilation and shell syntax check.
- Agent Skill metadata validation.
- Eleven offline smoke tests (updated seed and benchmark; project isolation, categories, and scheduler policy):
  - official registry parsing, task-view discovery, GitHub DESCRIPTION candidate, literature lead deduplication and unavailable-source handling;
  - curated seed uniqueness and profile resolution including OlinkAnalyze;
  - stable R version parsing and numerical comparison;
  - persistent runtime copy and unconfigured scheduler detection;
  - Windows Scheduled Task command creation (mocked);
  - Linux cron generation and preservation of unrelated cron entries (mocked);
  - macOS LaunchAgent configuration (mocked);
  - simulated R runtime introspection, staging, failed-install protection, health check, update, rollback and R-minor migration.

## Pending real-platform verification
The build environment does not contain R, and it is not the end user's computer. No claim is made that the real R package installer, OS scheduler registration, R binary upgrade or all 534 seed candidates have been successfully executed on Windows, macOS and Linux. The GitHub CI matrix is included to run a real starter CRAN/Bioconductor installation, namespace health check, and native one-shot scheduled trigger on every platform after publication. CI reports are uploaded as artifacts. The actual user computer must still pass `python scripts/manage.py schedule-test --timeout 150`; a hosted runner is not evidence that the user device is correctly configured.

This is a release candidate, not independently certified universal installation software.

Project mode: native CLI smoke tests verify project/global registration, skill-only mode without R, no writes in dry-run, selected categories, scope resolution and default discovery-only scheduling. The CI matrix includes an actual project-local jsonlite install and validates its isolation from the existing managed R library. These new platform-specific tests remain pending until the corresponding CI run finishes.
