args <- commandArgs(TRUE)
lib <- args[1]
.libPaths(c(lib,.Library),include.site=FALSE)
Sys.setenv(RGL_USE_NULL="TRUE")
targets <- readRDS(args[2])
result <- vapply(targets,function(pkg) tryCatch({
  suppressPackageStartupMessages(loadNamespace(pkg,lib.loc=lib))
  ""
},error=function(e)conditionMessage(e)),character(1))
saveRDS(result,args[3])
