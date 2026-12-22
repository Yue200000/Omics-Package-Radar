# R package manager backend. Invoked with Rscript --vanilla.
args <- commandArgs(trailingOnly = TRUE)
if (length(args) != 4L) stop("Usage: manage.R <plan|install|update|check> <library> <requested.tsv> <report.csv>")
mode <- args[[1]]; lib <- normalizePath(args[[2]], winslash = "/", mustWork = FALSE)
if (!mode %in% c("plan","install","update","check")) stop("Invalid mode")
dir.create(lib, recursive = TRUE, showWarnings = FALSE)
.libPaths(c(lib, .Library), include.site = FALSE)
mirror <- Sys.getenv("RADAR_CRAN_MIRROR", unset=Sys.getenv("RSPM", unset="https://cloud.r-project.org"))
if (!nzchar(mirror)) mirror <- "https://cloud.r-project.org"
options(repos = c(CRAN = mirror), timeout = 1200)
message("CRAN mirror: ", mirror)
# Honor explicit low-memory compilation settings and never exceed a user-configured job count.
ncpu <- suppressWarnings(as.integer(Sys.getenv("RADAR_R_INSTALL_CPUS", unset="1")))
if (is.na(ncpu) || ncpu < 1L) ncpu <- 1L
options(Ncpus=ncpu)
req <- readLines(args[[3]], warn = FALSE)
req <- unique(trimws(req[nzchar(trimws(req))]))
if (any(!grepl("^[A-Za-z][A-Za-z0-9.]*$", req))) stop("Invalid package name")
get_installed <- function() {
  x <- installed.packages(lib.loc = lib)
  if (nrow(x)) setNames(x[, "Version"], x[, "Package"]) else setNames(character(), character())
}
ver <- function(x, k) if (k %in% names(x)) unname(x[[k]]) else NA_character_
load_problem <- function(pkg) {
  tryCatch({
    suppressPackageStartupMessages(loadNamespace(pkg, lib.loc=lib))
    ""
  }, error=function(e) {
    detail <- conditionMessage(e)
    message("Namespace load failed: ",pkg,": ",detail)
    detail
  })
}
before <- get_installed()
if (mode %in% c("plan","install","update")) {
  if (!requireNamespace("BiocManager", quietly=TRUE)) {
    install.packages("BiocManager", lib=lib, dependencies=c("Depends","Imports","LinkingTo"))
  }
  if (!requireNamespace("BiocManager", quietly=TRUE)) stop("Unable to bootstrap BiocManager")
  repos <- BiocManager::repositories()
  options(repos=repos)
  av <- available.packages(repos=repos, filters=c("R_version","OS_type","subarch","duplicates"))
  if (!nrow(av)) stop("No compatible repositories available")
  avail <- setNames(av[, "Version"], av[, "Package"])
  req <- if (mode == "update") union(req,names(before)) else req
  to_install <- req[vapply(req,function(p) {
    a <- ver(avail,p); b <- ver(before,p)
    !is.na(a) && (is.na(b) || (mode == "update" && utils::compareVersion(a,b)>0))
  },logical(1))]
  if (mode != "plan" && length(to_install)) {
    # Use one compatible Bioconductor/CRAN resolver. No GitHub/archived package auto-execution.
    # to_install is already restricted to missing or newer packages in the managed library.
    # A same-version recommended package in .Library (e.g. MASS) must not be skipped.
    tryCatch(BiocManager::install(to_install, lib=lib, ask=FALSE, update=FALSE, force=TRUE,
      dependencies=c("Depends","Imports","LinkingTo"), Ncpus=ncpu), error=function(e) message("Installation error: ",conditionMessage(e)))
  }
} else { avail <- setNames(character(),character()); req <- union(req,names(before)); to_install <- character() }
after <- get_installed()
records <- lapply(req, function(p) {
  b <- ver(before,p); a <- ver(avail,p); n <- ver(after,p)
  detail <- if (mode!="plan" && !is.na(n)) load_problem(p) else ""
  status <- if (mode=="plan") {
    if(is.na(a)) "unavailable" else if(is.na(b)) "installable" else if(utils::compareVersion(a,b)>0) "update_available" else "installed"
  } else if (is.na(n)) {
    if (mode != "check" && is.na(a)) "unavailable" else "failed"
  } else if (nzchar(detail)) "load_failed"
    else if (mode=="update" && !is.na(a) && utils::compareVersion(a,n)>0) "update_failed"
    else if (p %in% to_install && !is.na(a) && utils::compareVersion(a,n)>0) "install_failed"
    else if (is.na(b)) "installed" else if (!identical(b,n)) "updated" else "healthy"
  data.frame(package=p,previous_version=b,available_version=a,installed_version=n,status=status,detail=detail,stringsAsFactors=FALSE)
})
out <- if(length(records)) do.call(rbind,records) else data.frame(package=character(),previous_version=character(),available_version=character(),installed_version=character(),status=character(),detail=character())
write.csv(out,args[[4]],row.names=FALSE,na="")
write.csv(data.frame(package=names(after),version=unname(after)),paste0(args[[4]],".snapshot.csv"),row.names=FALSE)
cat("R version:", R.version.string, "\n")
if (requireNamespace("BiocManager",quietly=TRUE)) cat("Bioconductor:",as.character(BiocManager::version()),"\n")
cat("Report:",args[[4]],"\n")
