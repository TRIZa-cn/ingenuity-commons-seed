"""Fail publication if the staged HTML, companion data and canonical graph diverge."""
import argparse
import html
import hashlib
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAGES = ('docs/index.html','docs/atlas_data.json','docs/river.html','docs/river-cyber.html',
         'docs/river-sci-history.html','docs/mobile/index.html')

# The mobile iframe embeds a separately curated, dated subset plus profiles.
# Require explicit review when replacing the subset. The graph grows independently.
MOBILE_SHA256 = 'd3b1df8bcfb3cb71a82d30592b6243ac353815efbf8d1b14e372ac8d169a6e17'



def check(read):
    page = read(PAGES[0]).decode()
    raw = read(PAGES[1])
    digest = hashlib.sha256(raw).hexdigest()
    if 'atlas_data.json?v=' + digest[:16] not in page:
        raise ValueError('Explorer revision does not match docs/atlas_data.json')
    inline = re.search(r'<script id="atlas-backup" type="application/json">(.*?)</script>', page, re.S)
    if not inline or inline[1].encode() != raw:
        raise ValueError('Offline backup must match the adjacent atlas exactly')
    atlas = json.loads(raw)
    graph = json.loads(read("atlas/human_thought_atlas.json"))
    # The explorer adds evidence and domain corrections to the source records.
    for field,keys in [('nodes',('id','title')),('edges',('source','target'))]:
        def project(dataset):
            return [tuple(row[k] for k in keys) for row in dataset[field]]
        if not graph[field] or project(graph)!=project(atlas):
            raise ValueError('Stale atlas ' + field)
    for filename in PAGES[2:-1]:
        data = json.loads(re.split(r';\r?\n', read(filename).decode().split('const atlas=',1)[1], maxsplit=1)[0])
        if ([x[0] for x in data['rows']] != [x['id'] for x in graph['nodes']] or
                [x[:2] for x in data['links']] != [[e['source'],e['target']] for e in graph['edges']]):
            raise ValueError('Stale snapshot in ' + filename)
    mobile = read(PAGES[-1]).decode()
    frame = re.search(r'<iframe\b[^>]*?\bsrcdoc="([^"]+)"', mobile, re.S)
    if not frame:
        raise ValueError('Mobile viewer missing its embedded document')
    inner = html.unescape(frame[1])
    data, _ = json.JSONDecoder().raw_decode(inner.split('const atlas=', 1)[1])
    packed = json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()
    if hashlib.sha256(packed).hexdigest() != MOBILE_SHA256:
        raise ValueError('Review and pin the new mobile snapshot before publishing')
    mobile_ids = {r[0] for r in data['rows']}
    if not mobile_ids or len(mobile_ids) != len(data['rows']) or not mobile_ids <= {n['id'] for n in graph['nodes']}:
        raise ValueError('Invalid mobile node identifier')
    if not data['links'] or any(a not in mobile_ids or b not in mobile_ids for a,b,*_ in data['links']):
        raise ValueError('Invalid mobile citation endpoints')
    print('Pages verified' ,digest[:16],len(atlas['nodes']),len(atlas['edges']))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--stage',action='store_true')
    args = parser.parse_args()
    if args.stage:
        subprocess.run(['git','add','--',*PAGES],cwd=ROOT,check=True)
        check(lambda path:subprocess.check_output(['git','show',':'+path],cwd=ROOT))
    else:
        check(lambda path:(ROOT/path).read_bytes())
