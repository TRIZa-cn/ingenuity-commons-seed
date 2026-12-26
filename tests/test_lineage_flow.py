import copy
import json
import unittest
from collections import defaultdict
from fractions import Fraction
from pathlib import Path

from scripts.build_reflexive_lineage_dag import (
    build_dataset, validate_dataset, render_interactive_html, render_static_svg, DOCS
)
from scripts.lineage_flow import allocate, fraction, historical_view, local_flow
from scripts.render_explorer import ATLAS_JSON, MICRO_DIR, enrich_contribution_shares


class LineageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ds = build_dataset()

    def test_reflexive(self):
        self.assertEqual(len(self.ds['nodes']), 28)
        self.assertEqual(sum(len(n['subnodes']) for n in self.ds['nodes']), 81)
        for n in self.ds['nodes']:
            for row in n['subnode_inputs'].values():
                if row:
                    self.assertEqual(sum(fraction(e['weight']) for e in row), 1)
                    self.assertEqual(sum(fraction(e['share_pct']) for e in row), 100)
        edges = {e['from']: e for e in self.ds['edges'] if e['to'] == 'N22-24'}
        node = next(n for n in self.ds['nodes'] if n['id']=='N22-24')
        self.assertEqual(node['ancestry']['N22-24.1'], {'N20-21':'1'})
        self.assertEqual(node['ancestry']['N22-24.2'], {'N20-21':'1/2', 'N14-17':'1/2'})
        self.assertEqual(edges['N20-21']['fraction'], '29/40')
        self.assertEqual(edges['N14-17']['fraction'], '11/40')

    def test_invalid_builds(self):
        for case in ('cycle','port','duplicate','micro','macro','chrono','outlet'):
            d = copy.deepcopy(self.ds)
            node = next(n for n in d['nodes'] if n['id']=='N22-24')
            edge = next(e for e in d['edges'] if e['to']=='N22-24')
            if case=='cycle':
                node['internal_edges'].append(['N22-24.2','N22-24.1'])
            if case=='duplicate':
                node['internal_edges'] *= 2
            if case=='port':
                edge['target_ports'][0]['sub']='missing'
            if case=='micro':
                node['subnode_inputs']['N22-24.2'][0]['share_pct']=49
            if case=='macro':
                edge['phi']=.55
            if case=='chrono':
                node['date_start']='2000-01-01'
            if case=='outlet':
                edge['source_ports']=[]
            with self.subTest(case=case), self.assertRaises(ValueError):
                validate_dataset(d)

    def test_reverse_list_order_and_multihop(self):
        n = next(n for n in self.ds['nodes'] if n['id']=='N11')
        parents = [e for e in self.ds['edges'] if e['to']=='N11']
        self.assertEqual(local_flow(n,parents),local_flow(dict(n,subnodes=n['subnodes'][::-1]),parents))
        self.assertEqual(n['ancestry']['N11.1'], {'N5':'1'})

    def test_historical(self):
        reversed_dates = set()
        for path in Path(MICRO_DIR).glob('*_micro.json'):
            raw=json.loads(path.read_text(encoding='utf8'))
            original=copy.deepcopy(raw)
            details, edges, refs = historical_view(raw)
            self.assertEqual(original,raw)
            totals=defaultdict(Fraction)
            for e in edges:
                totals[e['target']] += fraction(e['contrib_share_pct'])
            for k,amount in totals.items():
                self.assertEqual(amount + fraction(details[k].get('local_pct',0)),100)
            for n in raw['nodes']:
                rows=details[n['id']].get('inputs',{})
                self.assertEqual(sum(e['kind']=='internal' for row in rows.values() for e in row),
                                 len(n.get('internal_edges',[])))
                for row in rows.values():
                    if row:
                        self.assertEqual(sum(fraction(e['share_pct']) for e in row),100)
                        self.assertEqual(sum(fraction(e['weight']) for e in row),1)
            reversed_dates.update((r['source'],r['target']) for r in refs if r['reason']=='date')
            if 'S3' in details:
                self.assertEqual(sum(e['target']=='S3' for e in edges),2)
            if 'R2' in details:
                self.assertEqual(details['R2']['local_pct'],75)
        self.assertEqual(reversed_dates,{('R10','R17'),('R17','R18'),('R17','R20')})

    def test_atlas_after_overlay(self):
        a=json.loads(Path(ATLAS_JSON).read_text(encoding='utf8'))
        enrich_contribution_shares(a)
        totals=defaultdict(Fraction)
        for e in a['edges']:
            totals[e['target']]+=fraction(e['contrib_share_pct'])
            if e['evidence_tier']=='R1_unlocated_in_preprint':
                self.assertEqual(e['contrib_share_pct'],0)
        self.assertEqual(set(totals.values()),{100})

    def test_display(self):
        self.assertEqual(allocate([1,1,1]),[334,333,333])
        with self.assertRaises(ValueError):
            allocate([-1,2])

    def test_other_lineage(self):
        data=json.loads((DOCS/'cish_study_evolution_lineage.json').read_text(encoding='utf8'))
        dates={n['id']:n['date'] for n in data['nodes']}
        for e in data['edges']:
            self.assertLessEqual(dates[e['from']],dates[e['to']])

    def test_generated_views(self):
        for path,render in [('TRIZa_TIC_Reflexive_Lineage_Explorer_20261227.html',render_interactive_html),
                            ('fig_triza_tic_reflexive_lineage_20261227.svg',render_static_svg)]:
            self.assertEqual((DOCS/path).read_text(encoding='utf8'),render(self.ds))
