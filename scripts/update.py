"""公开RSS/页面发现 -> 候选队列；精选仅通过编辑审核发布。标准库，无密钥。"""
import argparse, hashlib, html, json, re, tempfile, os, urllib.request, urllib.robotparser, xml.etree.ElementTree as ET
from pathlib import Path
from datetime import datetime, timezone
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode
P=Path(__file__).resolve().parents[1]
UA='IdeaRadar/1.1 (+local personal research; public feeds only)'
def read(path,default):
 try:return json.loads(path.read_text())
 except FileNotFoundError:return default
def write(path,value):
 path.parent.mkdir(parents=True,exist_ok=True)
 fd,tmp=tempfile.mkstemp(dir=path.parent)
 with os.fdopen(fd,'w') as f:json.dump(value,f,ensure_ascii=False,indent=2)
 os.replace(tmp,path)
def canonical(url):
 p=urlsplit(url);q=[(k,v) for k,v in parse_qsl(p.query) if not k.startswith('utm_') and k not in ['fbclid','gclid']]
 return urlunsplit((p.scheme.lower(),p.netloc.lower(),p.path.rstrip('/'),urlencode(sorted(q)),''))
def fetch(url):
 with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':UA}),timeout=20) as r:return r.read().decode('utf-8','replace')
def clean(s):return html.unescape(re.sub('<[^>]+>',' ',s or '')).strip()
def media(s):
 images=list(dict.fromkeys(html.unescape(u) for u in re.findall(r'<img[^>]+src=["\'](https?://[^"\']+)',s)))[:6]
 videos=list(dict.fromkeys(html.unescape(u) for u in re.findall(r'(?:src|href)=["\'](https?://[^"\']+(?:\.mp4[^"\']*|youtube[^"\']*|vimeo[^"\']*|bilibili[^"\']*))',s)))[:3]
 return images,videos
def discover(s):
 raw=fetch(s['url'])
 if s['mode']=='rss':
  root=ET.fromstring(raw)
  for i in root.findall('.//item')[:s.get('limit',30)]:
   body=i.findtext('{http://purl.org/rss/1.0/modules/content/}encoded') or i.findtext('description') or ''
   images,videos=media(body)
   yield {'title':clean(i.findtext('title')),'url':i.findtext('link'),'published':i.findtext('pubDate') or '未知','summary':clean(i.findtext('description'))[:500],'images':images,'videos':videos,'language':s['language']}
 else:
  for url in list(dict.fromkeys(re.findall(s['link_pattern'],raw)))[:s.get('limit',20)]:
   yield {'title':'待编辑核实的中文品牌案例','url':url,'published':'未知','summary':'新发现的来源链接；尚未提取正文和完成编辑审核。','images':[],'videos':[],'language':'zh'}
def run(root=P):
 global P
 P=root
 db=read(P/'data/content.json',[]);candidates=read(P/'data/candidates.json',[])
 seen={canonical(x['url']) for x in db+candidates};now=datetime.now(timezone.utc).isoformat()
 log={'time':now,'added':0,'sources':[],'status':'成功','targets':{'案例':'5–10','灵感':'5–10','趋势':'3–5'},'note':'采集进入候选队列；达到70分且中文编辑审核通过后才发布，不凑数量。'}
 for s in read(P/'sources.json',[]):
  if not s.get('enabled'):continue
  try:
   count=0
   for x in discover(s):
    if not x.get('url') or canonical(x['url']) in seen:continue
    text=x['title']+' '+x['summary']
    if s.get('include') and not re.search(s['include'],text,re.I):continue
    x.update(id=hashlib.sha256(canonical(x['url']).encode()).hexdigest()[:16],source=s['name'],collected=now,status='候选待审核',type='灵感',tags=[],brand='未知',eventDate='未知',location='未知')
    candidates.append(x);seen.add(canonical(x['url']));count+=1
   log['added']+=count;log['sources'].append({'name':s['name'],'added':count,'status':'成功'})
  except Exception as e:log['sources'].append({'name':s['name'],'status':'失败','error':str(e)})
 if any(x['status']=='失败' for x in log['sources']):log['status']='部分失败'
 if log['sources'] and all(x['status']=='失败' for x in log['sources']):log['status']='失败'
 write(P/'data/candidates.json',candidates)
 log['lastSuccess']=now if log['status']!='失败' else next((x.get('lastSuccess') for x in read(P/'data/logs.json',[]) if x.get('lastSuccess')),None)
 write(P/'data/logs.json',([log]+read(P/'data/logs.json',[]))[:100]);print(json.dumps(log,ensure_ascii=False));return log
if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('--root',type=Path,default=P);args=parser.parse_args();run(args.root)
