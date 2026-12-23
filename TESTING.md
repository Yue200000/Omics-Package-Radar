# Release candidate test status

## Completed locally (2026-12-18)
- Python source compilation and shell syntax check.
- Agent Skill metadata validation.
- Thirteen offline smoke tests (updated seed and benchmark; project isolation, categories, and scheduler policy):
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

## RC6 validation additions
- Actual graphical Tk widget test on Linux (virtual display) and Windows, with selection and confirmation checks; macOS GUI remains to be verified on a desktop.
- The priority workflow tests OlinkAnalyze, limma/DESeq2/edgeR and Seurat/SingleCellExperiment/scater/scran, with installation logs as artifacts.
- Eight independent Linux audit shards attempt every curated seed candidate using a real R library and namespace loading; each emits CSV and JSON records. Missing, unavailable, failed and untested candidates remain explicit failures of full-seed validation. The audit is distinct from the full discovery registry.
- Release status must be determined from the matching GitHub Actions run, not the presence of a workflow.

The release workflow publishes a prerelease only after cross-platform and priority workflows pass on the same commit. Stable releases additionally require successful full-seed audits. It never replaces an existing release.

RC7: hidden project controls in default local-R mode, read-only runtime detection, non-destructive shared startup registration, profile preservation and idempotence; actual R startup test on all three platforms.

RC10 adds a disposable fresh-user end-to-end workflow: ZIP extraction into a path containing spaces, public launcher, existing R detection, real catalog, package installation and namespace loading, ordinary R startup, native scheduler registration and trigger, actual weekly maintenance on Windows, and final doctor. It runs the starter environment on Windows/macOS/Linux plus the exact 166-package four-domain selection on Windows. The source includes the test; results require completed Actions artifacts.

RC11 fixes the RC10 Linux fresh-user systemd timer start failure by verifying timer activity, cleaning up the unsuccessful owned timer, and falling back to cron; the native trigger check uses the registered backend. Real R namespace failure messages are captured rather than suppressed. RC10 Windows starter passed end-to-end including weekly update; Windows four-domain audit recorded 131 installed, 34 unavailable in current compatible repositories and one namespace failure, without promotion of the unhealthy staging library. These candidates remain in the audit.

RC12: the RC11 fresh-user starter workflow passed on all three platforms, including native Linux cron fallback and Windows weekly execution. RC11 Windows four-domain again failed (131 installed, 34 unavailable, scClassify fails because Cepo cannot install). Seed shard 0 showed the missing system library libMagick++-7.Q16.so.5 preventing SpatialExperiment and dependent package installation; RC12 adds the matching distribution ImageMagick development/runtime prerequisite to the seed workflow. No candidate or validation requirement removed.

RC13 changes awaiting real CI: explicitly install requested recommended packages into the managed library rather than skipping a same-version R-distribution copy (MASS, nnet, cluster); representative CI additionally asserts the actual loaded MASS namespace comes from that managed library. The Linux seed audit initializes rgl using its documented headless null device, retaining real package and dependency namespace checks; desktop OpenGL rendering is not certified. Fresh-user CI downloads the public commit ZIP over HTTPS (rather than generating a local git archive), records its SHA256, extracts into a path with spaces, and requires actual weekly maintenance on all starter platforms and the four-domain installation. The existing external Cepo/DelayedArray and cytolib/BH failures remain visible. rjags 5 requires JAGS 5, while Ubuntu 26.04's distribution package is JAGS 4.3.2; JointAI remains blocked unless an approved compatible JAGS 5 installation is available. No candidates removed and no release gate weakened.

RC14: RC13 cross-platform representative validation and all priority scientific package groups passed, including the managed MASS assertion. Linux anonymous ZIP onboarding with full weekly maintenance passed. Both Windows onboarding jobs downloaded the same SHA256 as Linux, but the test compared archive bytes with the checkout's platform-dependent line endings. RC14 uses the exact Git commit blob bytes for VERSION and SKILL.md, including a regression test with a CRLF checkout and a deliberately wrong version. The GitHub archive download, install, namespace, profile, schedule, weekly maintenance and doctor requirements are unchanged. The entire RC12 seed audit completed: 447 passed, 77 unavailable, and 10 failed; ChAMP is blocked by RPMM, archived from CRAN on 2026-11-30. These counts are from RC12, not an RC14 result.

RC15: RC14 passed all three representative platform tests, all priority groups, and full starter onboarding including weekly maintenance on Windows/macOS/Linux. Windows four-domain onboarding remained blocked (131 installed, 34 unavailable, scClassify failed through Cepo). RC14 seed artifacts contain 534 rows but only 533 distinct candidates: lipidR is duplicated, lipidr is missing because the case-insensitive sort used an unordered set as input. Counts were 449 passed, 78 unavailable rows (77 unique), 7 failed, 1 distinct candidate untested. RC15 fixes the deterministic case-sensitive tie-break and adds an aggregate artifact validation of the exact union, duplicate/missing records, install outcomes, and dependency health. It retains all 534 seed names and requires all real audits to pass. RC14 persistent third-party failures: CytoML, diffcyt, CATALYST and flowCore (cytolib/BH compile error); scClassify (Cepo/DelayedArray); JointAI (rjags requires JAGS 5); ChAMP (RPMM archived). No third-party code auto-execution or candidate removal.

RC16: owner explicitly removes the 84 RC15 candidates marked unavailable (77) or failed (7); the original 534-candidate audit remains publicly traceable at run 51235892044. New scope: 450 case-sensitive unique retained seeds, 127 four-domain candidates; all prior gates remain unchanged, and new real CI results are required. No claim is made that the removed packages passed or that the user computer was tested.
