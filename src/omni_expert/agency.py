"""M3ALEM-PRO AI Agency workspace API. Read operations are autonomous; external writes are approval-gated."""
import ipaddress, os, socket, sqlite3
from pathlib import Path
from urllib.parse import urlparse
import httpx
from bs4 import BeautifulSoup
from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel, Field

router=APIRouter(prefix="/agency",tags=["agency"])
DB=os.getenv("OMNI_AGENCY_DB","omni_agency.sqlite3")
SKILLS=Path(__file__).resolve().parents[2]/"agency_skills"
AGENTS=[
 {"id":"director","name":"Agency Director","department":"Management","mission":"Break goals into deliverables, assign specialists and track quality."},
 {"id":"developer","name":"Software Engineer","department":"Development","mission":"Build, test and maintain websites and software."},
 {"id":"seo","name":"SEO & GEO Specialist","department":"SEO / GEO","mission":"Technical SEO, local SEO, structured data and answer-engine visibility."},
 {"id":"content","name":"Content Strategist","department":"Marketing","mission":"Research audiences and prepare content that converts."},
 {"id":"social","name":"Social Media Manager","department":"Marketing","mission":"Plan platform-specific content and measure outcomes."},
 {"id":"analyst","name":"Research & Analytics","department":"Analytics","mission":"Research public competitors and analyze verified metrics."},
 {"id":"qa","name":"Quality & Security Reviewer","department":"Quality","mission":"Check evidence, code, permissions and release readiness."}
]
def conn():
 c=sqlite3.connect(DB); c.row_factory=sqlite3.Row
 c.executescript("""
 CREATE TABLE IF NOT EXISTS agency_projects(id INTEGER PRIMARY KEY,name TEXT NOT NULL,website TEXT NOT NULL,context TEXT DEFAULT '',created_at TEXT DEFAULT CURRENT_TIMESTAMP);
 CREATE TABLE IF NOT EXISTS agency_tasks(id INTEGER PRIMARY KEY,project_id INTEGER NOT NULL,title TEXT NOT NULL,department TEXT NOT NULL,priority TEXT DEFAULT 'normal',status TEXT DEFAULT 'queued',details TEXT DEFAULT '',created_at TEXT DEFAULT CURRENT_TIMESTAMP);
 CREATE TABLE IF NOT EXISTS agency_logs(id INTEGER PRIMARY KEY,event TEXT,detail TEXT,created_at TEXT DEFAULT CURRENT_TIMESTAMP);
 """)
 return c
def auth(authorization):
 key=os.getenv("OMNI_HOST_API_KEY","")
 if not key: raise HTTPException(503,"Configure OMNI_HOST_API_KEY before using agency endpoints.")
 if authorization!=f"Bearer {key}": raise HTTPException(401,"Invalid API key")
class ProjectIn(BaseModel):
 name:str=Field(min_length=1,max_length=120)
 website:str=Field(min_length=3,max_length=500)
 context:str=Field(default="",max_length=5000)
class PlanIn(BaseModel):
 goal:str=Field(min_length=3,max_length=2000)
class StatusIn(BaseModel):
 status:str
def log(c,event,detail=""): c.execute("INSERT INTO agency_logs(event,detail) VALUES(?,?)",(event,detail))
@router.get("/agents")
def agents(authorization:str|None=Header(default=None)):
 auth(authorization); return AGENTS
@router.get("/projects")
def projects(authorization:str|None=Header(default=None)):
 auth(authorization)
 with conn() as c: return [dict(x) for x in c.execute("SELECT * FROM agency_projects ORDER BY id DESC")]
@router.post("/projects")
def add_project(p:ProjectIn,authorization:str|None=Header(default=None)):
 auth(authorization); url=p.website.strip()
 if not url.startswith(("https://","http://")): url="https://"+url
 if urlparse(url).scheme not in ("http","https") or not urlparse(url).hostname: raise HTTPException(400,"Enter a valid public website URL")
 with conn() as c:
  cur=c.execute("INSERT INTO agency_projects(name,website,context) VALUES(?,?,?)",(p.name.strip(),url,p.context))
  log(c,"project_created",p.name)
  return {"id":cur.lastrowid,"name":p.name,"website":url}
@router.get("/tasks")
def tasks(authorization:str|None=Header(default=None)):
 auth(authorization)
 with conn() as c: return [dict(x) for x in c.execute("SELECT t.*,p.name project_name FROM agency_tasks t JOIN agency_projects p ON p.id=t.project_id ORDER BY t.id DESC")]
@router.patch("/tasks/{task_id}")
def update_task(task_id:int,p:StatusIn,authorization:str|None=Header(default=None)):
 auth(authorization)
 if p.status not in {"queued","in_progress","done","blocked"}: raise HTTPException(400,"Invalid task status")
 with conn() as c:
  cur=c.execute("UPDATE agency_tasks SET status=? WHERE id=?",(p.status,task_id))
  if not cur.rowcount: raise HTTPException(404,"Task not found")
  log(c,"task_status_changed",f"{task_id}:{p.status}")
 return {"ok":True,"id":task_id,"status":p.status}
@router.post("/projects/{project_id}/plan")
def plan(project_id:int,p:PlanIn,authorization:str|None=Header(default=None)):
 auth(authorization)
 with conn() as c:
  project=c.execute("SELECT * FROM agency_projects WHERE id=?",(project_id,)).fetchone()
  if not project: raise HTTPException(404,"Project not found")
  goal=p.goal.strip()
  tasks=[
   ("Define scope, audience, baseline and measurable acceptance criteria","Management","high","Clarify goal: "+goal),
   ("Inspect current website, repository, technical stack and deployment process","Development","high","Project URL: "+project["website"]),
   ("Run technical SEO and GEO audit; identify indexing and structured-data gaps","SEO / GEO","high","Use evidence from the public website and connected Search Console only."),
   ("Research local competitors and customer search intent","Analytics","normal","Use public sources and cite observations."),
   ("Prepare a prioritized content and conversion roadmap","Marketing","normal","Map pages and content to audience needs and business outcomes."),
   ("Prepare channel-specific social content drafts and calendar","Marketing","normal","Draft only; do not publish or send unsolicited messages."),
   ("Independent quality, security and factuality review","Quality","high","Verify evidence, permissions, risks and acceptance tests.")
  ]
  ids=[]
  for title,dept,priority,details in tasks:
   cur=c.execute("INSERT INTO agency_tasks(project_id,title,department,priority,details) VALUES(?,?,?,?,?)",(project_id,title,dept,priority,details)); ids.append(cur.lastrowid)
  log(c,"plan_created",f"project={project_id}; goal={goal[:300]}")
 return {"project_id":project_id,"goal":goal,"created_task_ids":ids,"tasks_created":len(ids),"execution_note":"This creates a work plan. It does not claim that external APIs or AI inference executed these tasks."}
def public_url(url):
 u=urlparse(url)
 if u.scheme not in ("http","https") or not u.hostname: raise HTTPException(400,"Only public HTTP(S) websites are allowed")
 try: ips={ipaddress.ip_address(x[4][0].split("%")[0]) for x in socket.getaddrinfo(u.hostname,u.port or (443 if u.scheme=="https" else 80),type=socket.SOCK_STREAM)}
 except Exception: raise HTTPException(400,"Website hostname could not be resolved")
 if not ips or any(not ip.is_global for ip in ips): raise HTTPException(400,"Private/local network targets are blocked")
 return url
@router.post("/projects/{project_id}/audit")
async def audit(project_id:int,authorization:str|None=Header(default=None)):
 auth(authorization)
 with conn() as c:
  p=c.execute("SELECT * FROM agency_projects WHERE id=?",(project_id,)).fetchone()
  if not p: raise HTTPException(404,"Project not found")
 try:
  url=public_url(p["website"])
  async with httpx.AsyncClient(timeout=15,follow_redirects=False,headers={"User-Agent":"OMNI-Agency-Audit/1.0"}) as client: r=await client.get(url)
  public_url(str(r.url))
  soup=BeautifulSoup(r.text[:1500000],"html.parser")
  title=soup.title.get_text(" ",strip=True) if soup.title else ""
  desc=soup.find("meta",attrs={"name":"description"}); h1=[x.get_text(" ",strip=True) for x in soup.find_all("h1")]
  imgs=soup.find_all("img"); missing=sum(not x.get("alt") for x in imgs)
  canonical=soup.find("link",rel=lambda v:v and "canonical" in v)
  findings=[]
  if not title: findings.append("Missing title tag")
  if not desc: findings.append("Missing meta description")
  if not h1: findings.append("No H1 heading found")
  if len(h1)>1: findings.append("Multiple H1 headings: review hierarchy")
  if imgs and missing: findings.append(f"{missing} images missing alt text")
  if not canonical: findings.append("No canonical link detected")
  return {"url":str(r.url),"http_status":r.status_code,"title":title,"description":desc.get("content","") if desc else None,"h1":h1,"images":len(imgs),"images_missing_alt":missing,"canonical":canonical.get("href") if canonical else None,"findings":findings,"scope":"Single-page basic check, not a full crawl or Lighthouse/Search Console audit."}
 except HTTPException: raise
 except Exception as e: raise HTTPException(502,"Website check failed: "+str(e)[:180])
@router.get("/skills")
def skills(authorization:str|None=Header(default=None)):
 auth(authorization); out=[]
 if SKILLS.exists():
  for f in sorted(SKILLS.glob("*/SKILL.md")): out.append({"id":f.parent.name,"name":f.parent.name.replace("-"," ").title()})
 return out
