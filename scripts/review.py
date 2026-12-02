"""发布已经由编辑完成的中文分析JSON；无AI或付费调用。"""
import argparse,json,re
from pathlib import Path
from update import read,write,canonical,P

def validate(x):
 for k in ['id','title','url','brand','eventDate','published','location','industry','activity','region','tags','collected','summary','source','analysis','score']:
  if k not in x:raise ValueError('缺少字段 '+k)
 if not re.search('[\u4e00-\u9fff]',x['title']+x['summary']):raise ValueError('必须提供中文标题与摘要')
 if not x['url'].startswith(('https://','http://')):raise ValueError('来源必须为真实HTTP链接')
 for k in ['overview','goal','insight','concept','execution','highlights','inspiration','scenarios']:
  if not x['analysis'].get(k):raise ValueError('缺少分析 '+k)
 values=list(x['score']['dimensions'].values())
 if len(values)!=5 or any(not isinstance(v,int) or v<0 or v>20 for v in values):raise ValueError('五维评分必须为0–20整数')
 if sum(values)!=x['score']['total'] or sum(values)<70:raise ValueError('评分不一致或低于70分')
 return x

def publish(path):
 x=validate(json.loads(Path(path).read_text()));db=read(P/'data/content.json',[])
 for old in db:
  if canonical(old['url'])==canonical(x['url']) and old['type']==x['type']:
   old.update(x);break
 else:db.append(x)
 write(P/'data/content.json',db)
 print('已发布：'+x['title'])
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('file');publish(ap.parse_args().file)
