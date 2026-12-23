# Open this file in a new R/RStudio session outside a project and click Source.
local({
  paths <- .libPaths()
  cat(R.version.string, "\nLibrary paths:\n")
  print(paths)
  manifest <- file.path(paths, ".omics-package-radar-manifest.csv")
  idx <- which(file.exists(manifest))
  if (!length(idx)) stop("No active Radar library. Restart R outside a project and check the R version and startup profile.")
  if (idx[1] != 1L) stop("Another R library takes precedence. Check .libPaths() before using Radar.")
  packages <- read.csv(manifest[1],stringsAsFactors=FALSE)
  cat(nrow(packages),"packages in the validated snapshot.\n")
  wanted <- intersect(c("jsonlite","limma","OlinkAnalyze","OlinkAnalyzeVignettes","FSelector","iClusterPlus","velociraptor","DMRcate","gdsfmt","mlbench"), packages$package)
  if(!length(wanted)) wanted <- head(packages$package,3L)
  for(pkg in wanted) {
    ns <- suppressPackageStartupMessages(loadNamespace(pkg))
    actual <- normalizePath(dirname(getNamespaceInfo(ns,"path")),winslash="/")
    stopifnot(identical(actual,normalizePath(paths[1],winslash="/")))
    cat(pkg,as.character(getNamespaceVersion(ns)),"OK\n")
  }
  cat("R startup and sample namespace checks passed.\n")
})
