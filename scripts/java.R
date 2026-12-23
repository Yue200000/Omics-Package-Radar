# Keep Java discovery local to this R session. Leave a working JAVA_HOME unchanged.
if (.Platform$OS.type == "windows") local({
  valid <- function(x) nzchar(x) & (file.exists(file.path(x,"bin/server/jvm.dll")) |
                                   file.exists(file.path(x,"jre/bin/server/jvm.dll")))
  home <- Sys.getenv("JAVA_HOME")
  if (!valid(home)) {
    roots <- c(file.path(Sys.getenv("ProgramFiles"),"Java"),
               file.path(Sys.getenv("ProgramFiles"),"Eclipse Adoptium"))
    java <- Sys.which("java")
    choices <- c(if (nzchar(java)) dirname(dirname(normalizePath(java, mustWork=FALSE))),
                 unlist(lapply(roots, function(p) if (dir.exists(p)) list.dirs(p,recursive=FALSE))))
    choices <- choices[valid(choices)]
    if (length(choices)) Sys.setenv(JAVA_HOME=choices[[1]])
  }
})
