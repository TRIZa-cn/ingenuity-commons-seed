import json
import tempfile
import unittest
from pathlib import Path
from scripts import render_river, render_river_cyber, tic_worker, ecs_merge_coordinator


class River(unittest.TestCase):
    def test_snapshot(self):
        root = Path(__file__).resolve().parents[1]
        graph = json.loads((root / 'atlas/human_thought_atlas.json').read_text(encoding='utf8'))
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'preview.html'
            graph['nodes'][0]['title'] = '</script><script>alert(0)</script>'
            render_river.render(graph, 'offline', p)
            text = p.read_text(encoding='utf8')
            self.assertNotIn('</script><script>alert', text)
            atlas = json.loads(text.split('const atlas=',1)[1].split(';\n',1)[0])
            self.assertEqual([n['id'] for n in graph['nodes']], [r[0] for r in atlas['rows']])
            self.assertEqual(len(graph['edges']), len(atlas['links']))
            graph['edges'].append(dict(source='unknown', target='unknown'))
            with self.assertRaises(ValueError):
                render_river.render(graph, 'offline', p)

    def test_cyber_river_snapshot(self):
        root = Path(__file__).resolve().parents[1]
        graph = json.loads((root / 'atlas/human_thought_atlas.json').read_text(encoding='utf8'))
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'river-cyber.html'
            graph['nodes'][0]['title'] = '</script><script>alert(1)</script>'
            render_river_cyber.render(graph, 'offline', p)
            text = p.read_text(encoding='utf8')
            self.assertNotIn('</script><script>alert', text)
            atlas = json.loads(text.split('const atlas=',1)[1].split(';\n',1)[0])
            self.assertEqual([n['id'] for n in graph['nodes']], [r[0] for r in atlas['rows']])
            self.assertEqual(len(graph['edges']), len(atlas['links']))
            cyber_rows = [r for r in atlas['rows'] if r[8] >= 0]
            self.assertGreaterEqual(len(cyber_rows), 350)
            self.assertEqual(set(r[8] for r in cyber_rows), {0, 1, 2, 3, 4})
            graph['edges'].append(dict(source='unknown', target='unknown'))
            with self.assertRaises(ValueError):
                render_river_cyber.render(graph, 'offline', p)

    def test_balance(self):
        self.assertEqual(tic_worker.DOMAIN_QUOTAS, ecs_merge_coordinator.DOMAIN_QUOTAS)
        self.assertEqual(sum(tic_worker.DOMAIN_QUOTAS.values()), 10000)
