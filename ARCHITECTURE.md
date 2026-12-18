# Architecture and acceptance criteria

## Responsibilities

| Component | Module | Contract |
|---|---|---|
| Agent interface | SKILL.md, agents/openai.yaml | Explain and invoke the CLI without routing research data to public services. |
| Bootstrap | install.cmd, install.ps1, install.sh, scripts/bootstrap.py | Locate Python/R, prepare persistent runner, register skill, install selected profile, validate scheduler. |
| Runtime | scripts/runtime.py | Enumerate Rscript installations and versions, R_HOME/library paths; check CRAN latest stable; explicit package-manager operations. |
| Registry | scripts/discover.py, references/catalog-seed.csv | Refresh official indexes, retain source provenance and record review-required GitHub/paper leads. |
| Package engine | scripts/manage.R + scripts/manage.py | Resolve compatible packages and install/update into staged generations; health check before promotion. |
| Migration | scripts/manage.py migrate | Rebuild package names using new compatible R release; retain old compiled library. |
| Scheduling | scripts/scheduler.py | Register, verify and remove one user-local OS-native weekly job. |
| Verification | scripts/test_smoke.py, .github/workflows | Offline tests plus real minimal package install on Windows/macOS/Linux CI. |

## State transitions

1. Download -> bootstrap -> runtime detection -> compatible starter install.
2. Successful namespace validation -> commit a version manifest -> switch current-library pointer -> verified scheduling -> final doctor.
3. Weekly discovery -> classify official package versions vs research leads -> R release check -> isolated package upgrade -> validate -> promote or keep current.
4. New R minor -> explicit interpreter selection -> rebuild previous package list in new version-specific library -> validate -> promote or preserve current.
5. Existing project libraries and renv lockfiles are out of scope unless explicitly requested.

## Three update classes

- **Catalog**: automatic weekly. Official package indexes are authoritative; GitHub/papers are discovery evidence.
- **R packages**: automatic weekly for already installed packages in the managed library. Newly discovered packages require explicit selection.
- **R runtime**: automatic weekly release check; explicit user-enacted OS update, because administrators, package managers and old compiled dependencies vary across platforms.

The distinction protects existing research software from silent compatibility changes. Automatically updating the agent's own code or downloading and executing newly found GitHub repositories is excluded.

## Definition of ready

- A functional Python 3.9+ process and valid Rscript are detected.
- Its R version, R_HOME and library paths are readable; user can select a nonstandard interpreter.
- Required starter packages install in a separate library, all staged namespaces load, and the active manifest is saved.
- Weekly native job is registered and its status is verified (unless explicitly disabled).
- The first catalog refresh records source success/failure; any partial source failure is visible. Official-source failure defers the weekly package update.
- Failure paths never mark unauthenticated, uninstalled or untested software as ready. A failed stage never changes the active library pointer.
- Offline tests pass and platform CI must separately verify actual R installation after publication. Scheduler registration depends on actual user device permissions and runtime conditions.

No cross-platform tool can guarantee all third-party packages, drivers, system libraries, network access and R versions will work on every computer. These acceptance checks provide an explicit, testable definition of setup success instead.
