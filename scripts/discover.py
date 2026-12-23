#!/usr/bin/env python3
"""Refresh the omics catalog; never install/execute discovered repository code."""
import argparse,csv,datetime as dt,gzip,json,os,re,sys,time,urllib.request,urllib.parse
from pathlib import Path
from html.parser import HTMLParser
from concurrent.futures import ThreadPoolExecutor
HERE=Path(__file__).resolve().parent
SOURCES={
 "cran":"https://cran.r-project.org/src/contrib/PACKAGES.gz",
 "bioc_software":"https://bioconductor.org/packages/release/bioc/src/contrib/PACKAGES.gz",
 "bioc_annotation":"https://bioconductor.org/packages/release/data/annotation/src/contrib/PACKAGES.gz",
 "bioc_experiment":"https://bioconductor.org/packages/release/data/experiment/src/contrib/PACKAGES.gz",
 "omics_taskview":"https://cran.r-project.org/web/views/Omics.html",
}
# Official curated task views for biomedical research and cross-cutting analyses.
RELATED_VIEWS=("ChemPhys","ClinicalTrials","Cluster","CompositionalData","Epidemiology",
 "ExperimentalDesign","GraphicalModels","MachineLearning","MedicalImaging","MetaAnalysis",
 "MissingData","MixedModels","NetworkAnalysis","Phylogenetics","ReproducibleResearch",
 "Robust","Spatial","Survival","Bayesian","CausalInference","HighPerformanceComputing")
SOURCES.update({"taskview_"+name:"https://cran.r-project.org/web/views/"+name+".html" for name in RELATED_VIEWS})
REGISTRY_FIELDS=["package","origin","version","depends","imports","linking_to","suggests","status","last_seen","url"]
FIELDS=["package","categories","tier","origin","version","status","evidence","url","last_seen"]
PKG_RE=re.compile(r"^[A-Za-z][A-Za-z0-9.]*$")
def now(): return dt.datetime.now(dt.timezone.utc)
def atomic_text(p,text):
 p.parent.mkdir(parents=True,exist_ok=True)
 tmp=p.with_name(p.name+".tmp");tmp.write_text(text,encoding="utf-8");tmp.replace(p)
def write_csv(p,rows,fields=FIELDS):
 p.parent.mkdir(parents=True,exist_ok=True)
 tmp=p.with_name(p.name+".tmp")
 with tmp.open("w",encoding="utf-8",newline="") as f:
  w=csv.DictWriter(f,fieldnames=fields,extrasaction="ignore");w.writeheader();w.writerows(rows)
 tmp.replace(p)
def csv_read(p):
 if not p.exists():return []
 with p.open(encoding="utf-8",newline="") as f:return list(csv.DictReader(f))
def excluded_packages():
 return {r["package"] for r in csv_read(HERE.parent/"references/excluded-packages.csv")}
def fetch(url,fixture=None,key=None,token=False):
 if fixture:
  p=fixture/(key or "")
  if not p.exists(): raise FileNotFoundError(p)
  raw=p.read_bytes()
 else:
  headers={"User-Agent":"Omics-environment-catalog/1.0","Accept":"application/json" if "api.github.com" in url else "*/*"}
  if token and os.environ.get("GITHUB_TOKEN"):headers["Authorization"]="Bearer "+os.environ["GITHUB_TOKEN"]
  with urllib.request.urlopen(urllib.request.Request(url,headers=headers),timeout=45) as h:raw=h.read(100_000_000)
 if raw[:2]==b"\x1f\x8b":raw=gzip.decompress(raw)
 return raw.decode("utf-8",errors="replace")
def dcf(s):
 out={}
 for block in re.split(r"\r?\n\s*\r?\n",s.strip()):
  d={}
  last=None
  for l in block.splitlines():
   m=re.match(r"^([A-Za-z][A-Za-z0-9./_-]*):\s*(.*)$",l)
   if m:last=m[1];d[last]=m[2].strip()
   elif last and l[:1].isspace():d[last]+=" "+l.strip()
  if PKG_RE.fullmatch(d.get("Package","")):out[d["Package"]]=d
 return out
class Links(HTMLParser):
 def __init__(self):super().__init__();self.packages=set()
 def handle_starttag(self,tag,attrs):
  if tag!="a":return
  h=dict(attrs).get("href","")
  q=urllib.parse.parse_qs(urllib.parse.urlparse(h).query)
  p=q.get("package",[""])[0]
  if not p:
   m=re.search(r"(?:^|/)package=([A-Za-z][A-Za-z0-9.]*)$",urllib.parse.urlparse(h).path)
   p=m.group(1) if m else ""
  if not p:
   m=re.search(r"/packages/([A-Za-z][A-Za-z0-9.]*)/(?:index\.html)?$",h)
   p=m.group(1) if m else ""
  if PKG_RE.fullmatch(p):self.packages.add(p)
def taskview(s):
 p=Links();p.feed(s);return p.packages
def refresh(state,fixture=None,days=7,skip_leads=False):
 state.mkdir(parents=True,exist_ok=True)
 stamp=now().date().isoformat()
 seed={r["package"]:r for r in csv_read(HERE.parent/"references/catalog-seed.csv")}
 excluded=excluded_packages()
 old={r["package"]:r for r in csv_read(state/"catalog.csv") if r["package"] not in excluded}
 catalog=dict(old); idx={}; errors={}; results={}; views={}
 def load_source(item):
  key,url=item
  try:
   content=fetch(url,fixture,key)
   parsed=taskview(content) if key=="omics_taskview" or key.startswith("taskview_") else dcf(content)
   if not parsed:raise ValueError("No packages parsed")
   return key,parsed,None
  except Exception as exc:return key,None,str(exc)
 with ThreadPoolExecutor(max_workers=8) as pool:
  for key,parsed,error in pool.map(load_source,SOURCES.items()):
   if error:errors[key]=error;continue
   results[key]=len(parsed)
   if key=="omics_taskview" or key.startswith("taskview_"):views[key]=parsed
   else:idx[key]=parsed
 tv=views.get("omics_taskview",set())
 related={}
 for view,members in views.items():
  if view=="omics_taskview":continue
  for pkg in members:related.setdefault(pkg,set()).add(view.removeprefix("taskview_"))
 # Keep a complete official registry distinct from the omics/research catalog.
 # Deduplicate by (package, repository) and retain stale rows on source errors.
 old_registry={(r["package"],r["origin"]):r for r in csv_read(state/"registry.csv")}
 registry={}
 for origin,source in idx.items():
  for pkg,meta in source.items():
   url=("https://cran.r-project.org/package="+pkg if origin=="cran" else
     "https://bioconductor.org/packages/release/"+{"bioc_software":"bioc","bioc_annotation":"data/annotation","bioc_experiment":"data/experiment"}[origin]+"/html/"+pkg+".html")
   registry[(pkg,origin)]=dict(package=pkg,origin=origin,version=meta.get("Version",""),
    depends=meta.get("Depends",""),imports=meta.get("Imports",""),linking_to=meta.get("LinkingTo",""),
    suggests=meta.get("Suggests",""),status="official_index",last_seen=stamp,url=url)
 for key,r in old_registry.items():
  if key not in registry:
   registry[key]=dict(r,status="not_in_current_index" if key[1] in idx else "stale_index")
 write_csv(state/"registry.csv",sorted(registry.values(),key=lambda r:(r["package"].lower(),r["origin"])),REGISTRY_FIELDS)
 allpkgs=set(seed)|tv|set(related)|set(old)
 for key in ["bioc_software","bioc_annotation","bioc_experiment"]:
  allpkgs|=set(idx.get(key,{}))
 for p in sorted(allpkgs-excluded,key=lambda p:(p.lower(),p)):
  s=seed.get(p,{})
  prev=old.get(p,{})
  cat=s.get("categories","") or prev.get("categories","")
  tier=s.get("tier","") or ("taskview" if p in tv else "related_taskview" if p in related else prev.get("tier","discovery"))
  evidence=set(filter(None,[s.get("evidence",""),*prev.get("evidence","").split(";")]))
  if p in tv:evidence.add("CRAN_Omics_Task_View")
  evidence.update("CRAN_Task_View_"+v for v in related.get(p,()))
  found=[]
  for key,source in idx.items():
   if p in source:found.append((key,source[p]))
  if found:
   # Prefer Bioconductor repository for its own package; CRAN only if absent.
   found.sort(key=lambda v:v[0]=="cran")
   origin,meta=found[0];evidence.add(origin)
   if not cat:cat="bioconductor_catalog" if origin.startswith("bioc") else "omics_taskview" if p in tv else ";".join("taskview_"+v for v in sorted(related.get(p,()))) or "research_catalog"
   url=("https://cran.r-project.org/package="+p if origin=="cran" else
     "https://bioconductor.org/packages/release/"+{"bioc_software":"bioc","bioc_annotation":"data/annotation","bioc_experiment":"data/experiment"}[origin]+"/html/"+p+".html")
   catalog[p]=dict(package=p,categories=cat,tier=tier,origin=origin,version=meta.get("Version",""),
     status="official_index",evidence=";".join(sorted(evidence)),url=url,last_seen=stamp)
  elif prev.get("status") in {"official_index","not_in_current_index","stale_index"}:
   v=dict(prev)
   origin=prev.get("origin","")
   v["status"]="not_in_current_index" if origin in idx else "stale_index"
   catalog[p]=v
  elif prev.get("status")=="github_candidate":
   catalog[p]=dict(prev)
  else:
   catalog[p]=dict(package=p,categories=cat,tier=tier,origin="unresolved",version="",status="candidate",
     evidence=";".join(sorted(evidence)),url="",last_seen="")
 # GitHub and literature are research leads, not executable packages.
 leads={}
 oldlead=state/"research-leads.json"
 if oldlead.exists():
  try:
   for item in json.loads(oldlead.read_text(encoding="utf-8")):leads[item["id"]]=item
  except (ValueError,KeyError):pass
 since=(now().date()-dt.timedelta(days=days)).isoformat()
 if not skip_leads:
  queries=["omics","proteomics","transcriptomics","metabolomics","single-cell","spatial-transcriptomics","biomarker","multiomics","lipidomics","epigenomics","genomics","mass-spectrometry","metagenomics","glycomics","immunopeptidomics","bioinformatics","Olink","phosphoproteomics"]
  for q in queries:
   key="github_"+q
   try:
    params=urllib.parse.urlencode({"q":f"{q} language:R pushed:>={since} archived:false","sort":"updated","order":"desc","per_page":50})
    d=json.loads(fetch("https://api.github.com/search/repositories?"+params,fixture,key,True))
    items=d.get("items",[]);results[key]=len(items)
    for i in items:
     if not i.get("full_name") or not i.get("html_url"):continue
     k="github:"+i["full_name"]
     leads[k]=dict(id=k,kind="github",title=i["full_name"],url=i["html_url"],description=i.get("description"),
        updated=i.get("pushed_at"),stars=i.get("stargazers_count"),default_branch=i.get("default_branch","HEAD"),
        package=leads.get(k,{}).get("package"),description_checked=(leads.get(k,{}).get("description_checked") if leads.get(k,{}).get("updated")==i.get("pushed_at") else None),status="review_required",last_seen=stamp)
   except Exception as e:errors[key]=str(e)
  try:
   q=f'FIRST_PDATE:[{since} TO {stamp}] AND ("R package" OR "Bioconductor" OR "R software") AND (omics OR proteomics OR transcriptomics OR metabolomics OR "single cell" OR spatial OR biomarker)'
   params=urllib.parse.urlencode({"query":q,"format":"json","pageSize":100,"resultType":"core"})
   d=json.loads(fetch("https://www.ebi.ac.uk/europepmc/webservices/rest/search?"+params,fixture,"europepmc"))
   items=d.get("resultList",{}).get("result",[]);results["europepmc"]=len(items)
   for i in items:
    key="paper:"+(i.get("doi") or i.get("id",""))
    if key=="paper:":continue
    url="https://doi.org/"+i["doi"] if i.get("doi") else "https://europepmc.org/article/"+i.get("source","MED")+"/"+i.get("id","")
    leads[key]=dict(id=key,kind="literature",title=i.get("title",""),url=url,doi=i.get("doi"),pmid=i.get("pmid"),
        published=i.get("firstPublicationDate"),abstract=i.get("abstractText",""),status="review_required",last_seen=stamp)
  except Exception as e:errors["europepmc"]=str(e)
 # Confirm GitHub package names using plain DESCRIPTION metadata, never execute repository code.
 if not skip_leads:
  candidates=[i for i in leads.values() if i.get("kind")=="github" and not i.get("description_checked")]
  candidates.sort(key=lambda i:(i.get("last_seen",""),i.get("stars") or 0),reverse=True)
  for i in candidates[:30]:
   repo=i["title"]
   if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+",repo):continue
   branch=urllib.parse.quote(i.get("default_branch") or "HEAD",safe="")
   url="https://raw.githubusercontent.com/"+repo+"/"+branch+"/DESCRIPTION"
   try:
    info=dcf(fetch(url,fixture,"description_"+repo.replace("/","_")))
    if not info:continue
    package,meta=next(iter(info.items()))
    if not meta.get("Version") or not meta.get("Title"):continue
    i["package"]=package;i["description_checked"]=stamp
    if package in excluded:continue
    i["package_version"]=meta.get("Version");i["license"]=meta.get("License")
    e=catalog.get(package)
    if e and e.get("status")=="official_index":
     e["evidence"]=";".join(sorted(set(e.get("evidence","").split(";"))|{"github_description"}))
    elif not e or e.get("status") in {"candidate","github_candidate"}:
     catalog[package]=dict(package=package,categories=(e or {}).get("categories","") or "github_discovery",tier=(e or {}).get("tier","discovery"),origin="github",version=meta["Version"],status="github_candidate",evidence="github_description;review_required",url=i["url"],last_seen=stamp)
   except Exception:
    # Not every search hit is an R package; retain it as an unverified lead.
    continue
  for i in leads.values():
   if i.get("kind")!="literature":continue
   # Only link a paper if its title begins with an exact catalog package identifier before a colon.
   m=re.match(r"^([A-Za-z][A-Za-z0-9.]*):\s",i.get("title",""))
   if m and m.group(1) in catalog:i["linked_package"]=m.group(1)
 current=sorted(catalog.values(),key=lambda r:r["package"].lower())
 write_csv(state/"catalog.csv",current)
 atomic_text(oldlead,json.dumps(sorted(leads.values(),key=lambda x:x["id"]),ensure_ascii=False,indent=2))
 changes=[dict(package=p,event=("new" if p not in old else "changed"),old_version=old.get(p,{}).get("version"),new_version=r.get("version"),status=r.get("status")) for p,r in catalog.items() if p not in old or any(r.get(f)!=old[p].get(f) for f in ("version","status","origin"))]
 report={"date":stamp,"source_counts":results,"source_errors":errors,"catalog_count":len(current),
  "official_count":sum(r["status"]=="official_index" for r in current),"seed_count":len(seed),
  "registry_unique_current":len({r["package"] for r in registry.values() if r["status"]=="official_index"}),
  "registry_records_current":sum(r["status"]=="official_index" for r in registry.values()),
  "registry_records_total":len(registry),"omics_taskview_count":len(tv),
  "related_taskview_unique_count":len(related),"related_taskviews_success":sum(k.startswith("taskview_") for k in views),
  "github_candidate_count":sum(r["status"]=="github_candidate" for r in current),
  "review_leads":len(leads),"changes":changes}
 atomic_text(state/"catalog-refresh.json",json.dumps(report,indent=2,ensure_ascii=False))
 print(json.dumps({k:v for k,v in report.items() if k!="changes"},ensure_ascii=False,indent=2))
 return 0 if all(k in results and results[k]>0 for k in ("cran","bioc_software","omics_taskview")) else 2
if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("--state",type=Path,required=True);p.add_argument("--fixture-dir",type=Path);p.add_argument("--days",type=int,default=7);p.add_argument("--skip-leads",action="store_true")
 a=p.parse_args();sys.exit(refresh(a.state,a.fixture_dir,a.days,a.skip_leads))
