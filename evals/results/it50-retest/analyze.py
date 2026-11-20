import json,glob,re,sys
S='/private/tmp/claude-501/kste-it50'
def dense(f):
  n=br=0
  for l in open(f):
    l=l.strip()
    if l.startswith('|'):
      for c in l.strip('|').split('|'):
        br+=c.count('<br')
        if len(re.findall(r'[다요]\.(?=\s|$)',c.split('<br>')[0]))>=2: n+=1
  return n,br
for a in ['old','new']:
  js=[json.loads(l) for f in glob.glob(f'{S}/{a}/evals/results/it50-r*/js*.jsonl') for l in open(f)]
  allp=sum(all(j['verdict']['pass']) for j in js); crit=sum(sum(j['verdict']['pass']) for j in js); tot=sum(len(j['verdict']['pass']) for j in js)
  inv=sum(bool(j['verdict'].get('invented')) for j in js); st=sum(bool(j['verdict'].get('stale')) for j in js)
  jr=[json.loads(l) for f in glob.glob(f'{S}/{a}/evals/results/it50-r*/judge.jsonl') for l in open(f)]
  rf=sum(1 for j in jr for k,v in j['verdict'].items() if isinstance(v,bool) and v is False and k!='pass') + sum(1 for j in jr if j['verdict'].get('pass') is False)
  ag=[dense(f) for f in glob.glob(f'{S}/{a}/evals/results/it50-r*/*/agent+short/S5[5-7].md')]
  sh=[dense(f) for f in glob.glob(f'{S}/{a}/evals/results/it50s-r*/*/S5[5-7].md')]
  shall=[dense(f) for f in glob.glob(f'{S}/{a}/evals/results/it50s-r*/*/S*.md')]
  print(f"{a}: S45-54 전체통과 {allp}/{len(js)} 기준 {crit}/{tot} 지어냄 {inv} 정정전 {st} | 회귀 실패 {rf}/{len(jr)} | 붙은칸 skill {sum(x[0] for x in ag)} br {sum(x[1] for x in ag)} | 짧은판만 붙은칸 {sum(x[0] for x in sh)} br {sum(x[1] for x in sh)} (전체 {len(shall)}개)")
