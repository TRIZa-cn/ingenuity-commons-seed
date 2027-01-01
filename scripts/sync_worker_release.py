"""Single release gate for website mirrors, generated explorer, recruitment and README."""
from pathlib import Path
import base64,argparse,hashlib,json,re,io,zipfile,urllib.request
root=Path(__file__).resolve().parents[1]
def check(ok,reason):
    if not ok:raise ValueError(reason)
def run():
    p=argparse.ArgumentParser()
    p.add_argument('--write',action='store_true')
    p.add_argument('--online',action='store_true')
    p.add_argument('--site',type=Path,help='optional local tic-pool index.html')
    args=p.parse_args()
    data=json.loads((root/'releases/worker.json').read_bytes())
    v,h=data['version'],data['sha256']
    check(data['channel']=='recommended' and data['schema']=='tic.worker.release.v1','unapproved release')
    check(re.fullmatch(r'RC[0-9]+(?:[.][0-9]+){1,2}',v) and re.fullmatch('[0-9a-f]{64}',h),'release identity')
    name='TIC-Worker-'+v+'.zip'
    url='https://triza.cn/tic/'+name
    raw=(root/'docs/downloads'/name).read_bytes()
    check(hashlib.sha256(raw).hexdigest()==h,'public archive mismatch')
    check((root/'docs/downloads'/(name+'.sha256')).read_text().split()==[h,name],'public checksum mismatch')
    if args.online:
        def get(u,n):
            with urllib.request.urlopen(u,timeout=35) as r:
                check(r.geturl()==u and r.status==200,'unexpected redirect')
                return r.read(n)
        check(get(url+'.sha256',500).decode().strip().split()==[h,name],'sidecar mismatch')
        raw=get(url,16000000)
        check(hashlib.sha256(raw).hexdigest()==h,'archive mismatch')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        check(len(set(z.namelist()))==len(z.namelist()) and sum(f.file_size for f in z.infolist())<80000000,'archive limits')
        graph=json.loads(z.read('atlas/human_thought_atlas.json'))
        check((len(graph['nodes']),len(graph['edges']))==(data['nodes'],data['edges']),'snapshot mismatch')
        check(v in z.read('README.md').decode() and 'run.py' in z.namelist(),'wrong package')
    files=[root/i for i in ['README.md','scripts/render_explorer.py','docs/index.html','docs/TIC_VOLUNTEER_INVITATION_CARD_10SEC.md','docs/BUPT_GRADUATE_SCHOOL_INITIATIVE_TIC.md','docs/GRADUATE_SCHOOL_INITIATIVE_TIC.md']]
    if args.site:files.append(args.site)
    edits={}
    for f in files:
        s=f.read_text()
        # Only modify the UI, never the embedded graph or historical releases.
        a,sep,b=(s,'','') if f.suffix=='.py' else s.partition('<script id="atlas-backup"')
        def patch(line):
            if 'Byline' in line and 'TIC-Worker-' not in line:return line
            if 'RC' in line and ('TIC-Worker-' in line or 'data-worker-version' in line or '启动包' in line or '话术' in line or '补图' in line or '招募' in line or '自动扩图' in line or '最新' in line):
                line=re.sub(r'RC[0-9]+(?:[.][0-9]+){1,2}',v,line)
            if ('data-worker-hash' in line or 'id="worker-public" data-digest=' in line or '整包 SHA-256' in line or 'TIC-Worker-' in line
                or re.fullmatch(r'\s*[#`]?\s*[a-f0-9]{64}`?\s*',line)):
                line=re.sub('[a-f0-9]{64}',h,line)
            return line
        a=''.join(map(patch,a.splitlines(True)))
        a=re.sub(r'内置 [0-9,]+ 节点和 [0-9,]+ 条边的离线快照',f"内置 {data['nodes']:,} 节点和 {data['edges']:,} 条边的离线快照",a)
        check(name in a,f'missing link in {f}')
        if f.suffix=='.html':
            check('data-worker-zip' in a and 'id="worker-sync"' in s,'missing live sync')
            check((root/'scripts/worker-panel.js').read_text() in s,'stale worker panel')
        if f!=args.site:check(h in a,f'missing checksum in {f}')
        if a+sep+b!=s:edits[f]=a+sep+b
        if f.name=='TIC_VOLUNTEER_INVITATION_CARD_10SEC.md':
            cards=[]
            for label in ['A','B']:
                block=a.split('### 话术 '+label+'：')[1].split('\n\n',1)[1].split('\n\n')[0]
                cards.append(re.sub(r'(?m)^> ?', '',block).replace('**','').replace('`',''))
            check(v in cards[0] and h in cards[0] and all(len(c)>10 for c in cards),'missing invitation')
            data['cards']=cards
    manifest=root/'docs/worker-release.json'
    body=json.dumps(data,ensure_ascii=False,indent=2)+'\n'
    if manifest.read_text()!=body:edits[manifest]=body
    for f in [root/'docs/index.html']+([args.site] if args.site else []):
        src=edits.get(f,f.read_text())
        dst,n=re.subn(r'(<script id="worker-backup" type="application/octet-stream">)[^<]*(</script>)',lambda m:m[1]+base64.b64encode(body.encode()).decode()+m[2],src)
        check(n==1,'missing Worker fallback')
        if dst!=src:edits[f]=dst
    if not args.write:check(not edits,'stale release references: '+str(list(edits)))
    for f,value in edits.items():f.write_text(value)
    print('PASS',v,h,'files',len(files),'updated',len(edits))
if __name__=='__main__':run()
