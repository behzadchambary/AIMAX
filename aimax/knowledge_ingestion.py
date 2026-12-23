"""Permission-gated RSS/sitemap ingestion. No arbitrary search-result scraping."""
import hashlib, os, re, time, urllib.parse, urllib.robotparser
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from html.parser import HTMLParser
import requests
from .extensions import db
from .models import KnowledgeSource, KnowledgeChunk

UA="AIMAX-KnowledgeBot/1.0 (+knowledge-ingestion; contact administrator)"
class TextExtractor(HTMLParser):
    def __init__(self):
        super().__init__(); self.parts=[]; self.skip=0; self.title=False; self.page_title=""
    def handle_starttag(self,tag,attrs):
        if tag in ("script","style","nav","footer","header","noscript"): self.skip+=1
        if tag=="title": self.title=True
    def handle_endtag(self,tag):
        if tag in ("script","style","nav","footer","header","noscript") and self.skip: self.skip-=1
        if tag=="title": self.title=False
    def handle_data(self,data):
        value=" ".join(data.split())
        if not value:return
        if self.title: self.page_title=value
        elif not self.skip and len(value)>35:self.parts.append(value)

def _allowed(url):
    p=urllib.parse.urlparse(url)
    return p.scheme=="https" and bool(p.hostname) and not p.username and not p.password

def _robots_allows(url, session):
    p=urllib.parse.urlparse(url); robots=f"{p.scheme}://{p.netloc}/robots.txt"
    try:
        response=session.get(robots,timeout=12,headers={"User-Agent":UA})
        if response.status_code>=400:return False
        parser=urllib.robotparser.RobotFileParser(); parser.parse(response.text.splitlines())
        return parser.can_fetch(UA,url)
    except requests.RequestException:return False

def _urls(source, session):
    if source.source_type=="rss":
        root=ET.fromstring(session.get(source.url,timeout=20,headers={"User-Agent":UA}).content)
        for item in root.findall(".//item"):
            link=item.findtext("link"); title=item.findtext("title") or ""
            if link: yield link,title
        for entry in root.findall(".//{*}entry"):
            link=next((x.attrib.get("href") for x in entry.findall("{*}link") if x.attrib.get("rel","alternate")=="alternate"),None)
            if link: yield link,entry.findtext("{*}title") or ""
    else:
        root=ET.fromstring(session.get(source.url,timeout=20,headers={"User-Agent":UA}).content)
        for loc in root.findall(".//{*}loc"):
            if loc.text: yield loc.text.strip(),""

def refresh_source(source_id, max_pages=25):
    source=KnowledgeSource.query.get(source_id)
    if not source or not source.enabled or not source.permission_confirmed or not source.license_name.strip():
        raise ValueError("منبع باید فعال، دارای مجوز/اجازه ثبت‌شده و دارای مجوز استفاده باشد.")
    session=requests.Session(); session.headers.update({"User-Agent":UA})
    headers={}
    if source.etag: headers["If-None-Match"]=source.etag
    if source.last_modified: headers["If-Modified-Since"]=source.last_modified
    response=session.get(source.url,headers=headers,timeout=20)
    if response.status_code==304:
        source.last_checked_at=datetime.now(timezone.utc); db.session.commit(); return {"unchanged":True,"indexed":0}
    response.raise_for_status()
    source.etag=response.headers.get("ETag"); source.last_modified=response.headers.get("Last-Modified")
    indexed=0
    for url,feed_title in list(_urls(source,session))[:max_pages]:
        if not _allowed(url) or urllib.parse.urlparse(url).hostname != urllib.parse.urlparse(source.url).hostname or not _robots_allows(url,session): continue
        try:
            page=session.get(url,timeout=20,headers={"User-Agent":UA}); page.raise_for_status()
            parser=TextExtractor(); parser.feed(page.text[:2_000_000])
            content="\n".join(parser.parts)
            if len(content)<180: continue
            title=(feed_title or parser.page_title or url)[:300]
            # Keep bounded, auditable excerpts; do not mirror entire websites.
            content=content[:12000]
            digest=hashlib.sha256((url+"\n"+content).encode()).hexdigest()
            row=KnowledgeChunk.query.filter_by(content_hash=digest).first()
            if not row:
                row=KnowledgeChunk(source_id=source.id,source_url=url,title=title,content=content,
                    language=source.language,status="draft",content_hash=digest)
                db.session.add(row); indexed+=1
        except requests.RequestException:
            continue
        time.sleep(0.4)
    source.last_checked_at=datetime.now(timezone.utc); source.last_success_at=source.last_checked_at; source.last_error=None
    db.session.commit()
    return {"unchanged":False,"indexed":indexed}

def refresh_enabled_sources(limit=20):
    rows=KnowledgeSource.query.filter_by(enabled=True,permission_confirmed=True).order_by(KnowledgeSource.last_checked_at.asc()).limit(limit).all()
    results=[]
    for row in rows:
        try: results.append({"source_id":row.id,**refresh_source(row.id)})
        except Exception as exc:
            db.session.rollback()
            current=KnowledgeSource.query.get(row.id)
            if current: current.last_checked_at=datetime.now(timezone.utc); current.last_error=str(exc)[:950]; db.session.commit()
            results.append({"source_id":row.id,"error":str(exc)[:300]})
    return results
