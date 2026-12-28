"""Fail publication if the staged HTML, companion data and canonical graph diverge."""
import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAGES = ('docs/explorer.html','docs/atlas_data.json','docs/river.html','docs/river-cyber.html','docs/index.html','docs/river-sci-history.html')


def check(read):
    if read('docs/index.html') != read('docs/river.html') or b'href="explorer.html"' not in read('docs/index.html'):
        raise ValueError('The homepage must be the current river with its deep analysis link')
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
    for filename in PAGES[2:]:
        data = json.loads(read(filename).decode().split('const atlas=',1)[1].split(';\n',1)[0])
        if ([x[0] for x in data['rows']] != [x['id'] for x in graph['nodes']] or
                [x[:2] for x in data['links']] != [[e['source'],e['target']] for e in graph['edges']]):
            raise ValueError('Stale snapshot in ' + filename)
    print('Pages verified',digest[:16],len(atlas['nodes']),len(atlas['edges']))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--stage',action='store_true')
    args = parser.parse_args()
    if args.stage:
        subprocess.run(['git','add','--',*PAGES],cwd=ROOT,check=True)
        check(lambda path:subprocess.check_output(['git','show',':'+path],cwd=ROOT))
    else:
        check(lambda path:(ROOT/path).read_bytes())
