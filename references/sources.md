# Catalog evidence and selection

## Authoritative registries (refresh weekly)
- CRAN Omics Task View: https://cran.r-project.org/web/views/Omics.html — maintained curated list; source https://github.com/cran-task-views/Omics. The research catalog additionally tracks 21 relevant official CRAN Task Views, including MachineLearning, ChemPhys, Survival, ClinicalTrials, MissingData, NetworkAnalysis and Spatial (see https://cran.r-project.org/web/views/). These supporting packages are labelled separately and are not bulk-installed by default.
- CRAN package index: https://cran.r-project.org/src/contrib/PACKAGES.gz — confirm stable CRAN package name, repository version and dependency metadata.
- Bioconductor current release software index: https://bioconductor.org/packages/release/bioc/src/contrib/PACKAGES.gz — discovery of all software packages, not automatic bulk installation. Annotation and experiment data repositories are indexed separately to avoid unexpectedly installing very large data.
- Bioconductor biocViews: https://bioconductor.org/packages/release/bioc/html/biocViews.html — controlled ontology for software and data; use package documentation and biocViews to refine categories.
- Bioconductor dashboard: https://bioconductor.org/dashboard/ — new packages and build/health monitoring.
- BiocManager: https://bioconductor.org/install/ — resolve the Bioconductor release compatible with the user's R version. Latest discovery metadata may differ from the locally installable release.

## GitHub collections and targeted upstream sources
- GPTomics/bioSkills: https://github.com/GPTomics/bioSkills — broad technical workflows, package references and tool choices. See `bioskills-benchmark.csv` for the targeted 73-name package cross-check and upstream evidence.
- ClawBio: https://github.com/ClawBio/ClawBio — reproducible execution, dependencies, tests.
- K-Dense-AI/scientific-agent-skills: https://github.com/K-Dense-AI/scientific-agent-skills — scientific package-specific guidance.
- Olink-Proteomics/OlinkRPackage: https://github.com/Olink-Proteomics/OlinkRPackage — Olink NPX workflow; prefer CRAN OlinkAnalyze and OlinkAnalyzeVignettes.
- GitHub repository search API: https://docs.github.com/en/rest/search/search — weekly R-language, omics-keyword, recently pushed repository leads. A repository is a discovery lead, not proof it is a trustworthy R package, and is never executed automatically.

## Research literature and methodological anchors
- The tidyomics ecosystem: enhancing omic data analyses. Nature Methods 2024. https://doi.org/10.1038/s41592-024-02299-2
- Giotto Suite: a multiscale and technology-agnostic spatial multiomics analysis ecosystem. Nature Methods 2025. https://doi.org/10.1038/s41592-025-02817-w
- Multi-omics integration of proteomics and metabolomics in pediatric health and disease. Communications Medicine 2026. https://doi.org/10.1038/s43856-026-01934-7 — integration methods including mixOmics.
- RFLOMICS: Bioconductor workflow documentation: https://bioconductor.org/packages/release/bioc/html/RFLOMICS.html
- MSstats end-to-end workflow: https://bioconductor.org/packages/release/bioc/vignettes/MSstats/inst/doc/MSstatsWorkflow.html
- DEqMS and DEP: https://bioconductor.org/packages/release/bioc/html/DEqMS.html ; https://bioconductor.org/packages/release/bioc/html/DEP.html
- Weekly literature discovery: Europe PMC search API https://europepmc.org/RestfulWebService. Save titles, DOI/PMID, abstracts if available and publication dates; do not infer package validity from title alone.

## Classification and trust
The seed is a high-coverage, manually curated candidate set and is not an exhaustive or independently installation-tested list. Resolve each candidate against the actual user's standard CRAN/Bioconductor repository before installing. The research catalog contains seed packages, complete Bioconductor indexes and 22 official task views. The separate registry contains all official CRAN/Bioconductor indexed names and their dependency metadata; this is not a count of validated omics packages. All official registry entries are discoverable; do not install all Bioconductor software and data packages by default. GitHub and literature candidates require review (DESCRIPTION, actual package name, upstream/DOI, license, reproducibility, compatibility, security, and scientific relevance). Never run code from papers or repository README files merely because they are discovered. Prefer official releases when available.
