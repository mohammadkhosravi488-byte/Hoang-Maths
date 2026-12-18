"""Crawl public Hoang Maths pages and index links without downloading protected files.
Run on an internet-connected computer: python migrate.py --output imported-catalog.json
Requires BeautifulSoup: python -m pip install beautifulsoup4
"""
import argparse, json, pathlib, re, time, hashlib
from collections import deque
from urllib.parse import urlsplit, urlunsplit, urljoin, parse_qs, unquote
from urllib.request import Request, urlopen
from bs4 import BeautifulSoup
BASE='https://sites.google.com/education.nsw.gov.au/hoangmaths'
ROOT=pathlib.Path(__file__).resolve().parent

def normal(u, current):
    u=urljoin(current,u.strip());x=urlsplit(u)
    if x.scheme not in ('http','https'):return ''
    if x.hostname in ('google.com','www.google.com') and x.path=='/url':return normal(parse_qs(x.query).get('q',parse_qs(x.query).get('url',['']))[0],current) if parse_qs(x.query).get('q') or parse_qs(x.query).get('url') else ''
    if internal(u):return urlunsplit((x.scheme,x.netloc,x.path.rstrip('/'),'',''))
    return urlunsplit((x.scheme,x.netloc,x.path,x.query,''))

def internal(u):
    x=urlsplit(u);return x.hostname=='sites.google.com' and (x.path.rstrip('/')==urlsplit(BASE).path or x.path.startswith(urlsplit(BASE).path+'/'))

def classify(u,label):
    h=urlsplit(u).hostname or '';s=label.lower()
    if h in ('youtube.com','www.youtube.com','m.youtube.com','youtu.be','www.youtube-nocookie.com'):return 'Video'
    if 'worksheet' in s:return 'Worksheet'
    if 'exam' in s or 'marking' in s or 'trial' in s:return 'Exam'
    if h in ('drive.google.com','docs.google.com'):return 'Notes'
    return 'Link'

def parse(html,url):
    soup=BeautifulSoup(html,'html.parser');title=soup.title.get_text(' ',strip=True) if soup.title else ''
    title=re.sub(r'^Hoang Maths\s*[-–—]\s*','',title).strip() or urlsplit(url).path.rsplit('/',1)[-1]
    if 'sign in' in title.lower() and not soup.select_one('[role=main],main'):raise ValueError('Sign-in required')
    pages={}
    for a in soup.select('a[href]'):
        u=normal(a['href'],url)
        if internal(u) and not u.endswith('/none') and u!=url:pages.setdefault(u,a.get_text(' ',strip=True))
    main=soup.select_one('[role=main]') or soup.select_one('main') or soup.select_one('div[role=main]')
    if main is None:
        # No reliable content region: retain page links, flag for review instead of scraping nav.
        raise ValueError('Could not identify Google Sites main content')
    items=[];seen=set();previous=''
    for el in main.select('a[href], iframe[src], img[src], [data-url]'):
        raw=el.get('href') or el.get('src') or el.get('data-url') or '';u=normal(raw,url)
        if not u or internal(u) or u in seen:continue
        host=urlsplit(u).hostname or ''
        if host in ('accounts.google.com','support.google.com','www.google.com') or 'gstatic.com' in host:continue
        label=el.get_text(' ',strip=True) or el.get('title') or el.get('alt') or ''
        if el.name=='img':
            # Keep original image references, not copies; images may expire or need permission.
            if not label:label='Original image'
            kind='Image'
        else:
            if not label:label='Embedded video' if 'youtube' in host else 'Embedded resource'
            if label.strip(' |').lower() in ('worksheet','worksheets') and previous:label=previous+' — worksheet'
            kind=classify(u,label)
            if kind=='Video':previous=label
        seen.add(u);items.append({'title':label.strip(' |')[:300],'url':u,'kind':kind,'origin':url})
    return title,pages,items

def fetch(url):
    req=Request(url,headers={'User-Agent':'HoangMathsMigration/1.0 (public resource index)'})
    with urlopen(req,timeout=25) as f:
        if not internal(f.geturl()):raise ValueError('Redirected outside public source site; may require sign-in')
        return f.read(12_000_000)

def run(input_path,output_path,limit,delay):
    d=json.loads(pathlib.Path(input_path).read_text(encoding='utf-8'));q=deque([BASE]+[c['url'] for c in d['courses']]+[t['url'] for c in d['courses'] for t in c['topics'] if internal(t['url'])]);done=set();failed={};results={};labels={}
    while q and len(done)<limit:
        url=normal(q.popleft(),BASE+'/');
        if not internal(url) or url in done:continue
        done.add(url)
        try:
            title,pages,links=parse(fetch(url),url);results[url]=(title,links);print(f'{len(done):3d} {title[:65]}: {len(links)} links',flush=True)
            for u,label in pages.items():
                labels.setdefault(u,label)
                if u not in done:q.append(u)
        except Exception as e:failed[url]=str(e);print(f'FAIL {url}: {e}',flush=True)
        time.sleep(delay)
    added=0;new_topics=0;unassigned=[]
    for url,(name,links) in results.items():
        # Prefer explicit seed matches; also discover every new course subpage.
        matches=[(c,t) for c in d['courses'] for t in c['topics'] if normal(t['url'],BASE+'/')==url and not t.get('fallback')]
        if not matches:
            cs=[c for c in d['courses'] if url.startswith(c['url']+'/') or url==c['url']]
            if not cs:
                if links:unassigned.append({'url':url,'title':name,'links':links})
                continue
            if not links and url==cs[0]['url']:continue
            c=max(cs,key=lambda c:len(c['url']));t={'id':'import-'+hashlib.sha1(url.encode()).hexdigest()[:18],'title':labels.get(url) or name,'url':url,'kind':'Exam' if 'exam' in name.lower() else 'Topic','links':[],'fallback':False};c['topics'].append(t);matches=[(c,t)];new_topics+=1
        for c,t in matches:
            known={r['url'] for r in t['links']}
            for r in links:
                if r['url'] not in known:t['links'].append(r);known.add(r['url']);added+=1
    d['migration']='partial' if failed or q else 'crawl-completed';report={'attempted':len(done),'successful':len(results),'failed':failed,'new_topics':new_topics,'new_links':added,'unassigned_pages':unassigned,'queue_remaining':len(set(q)-done),'warning':'Review source navigation, permission-restricted embeds, unassigned pages and failed URLs. This is not a proof of full migration.'}
    output=pathlib.Path(output_path);output.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8');output.with_name(output.stem+'-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps({k:v for k,v in report.items() if k not in ('failed','unassigned_pages')},indent=2))
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--input',default=str(ROOT/'catalog.json'));ap.add_argument('--output',default='imported-catalog.json');ap.add_argument('--limit',type=int,default=500);ap.add_argument('--delay',type=float,default=.25);a=ap.parse_args();run(a.input,a.output,a.limit,max(.1,a.delay))
