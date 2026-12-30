import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from frontier import initialize,reserve

class LeaseTest(unittest.TestCase):
    def test_race_expiry_retry(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"test.db"
            keys = ['OA_W'+str(i) for i in range(100)]
            with sqlite3.connect(path) as db:
                initialize(db)
            def request(i, now=1):
                with sqlite3.connect(path,timeout=10) as db:
                    db.execute('BEGIN IMMEDIATE')
                    return reserve(db,str(i),{'candidates': keys[:96]},now,set(keys[:60]))
            with ThreadPoolExecutor(16) as workers:
                leases=list(workers.map(request,range(40)))
            granted=[w for lease in leases for w in lease['works']]
            self.assertEqual(len(granted),60)
            self.assertEqual(len(set(granted)),60)
            self.assertEqual(request(0,2),leases[0])
            self.assertEqual(request(99,1800)['works'],[])
            with sqlite3.connect(path) as db:
                stats = db.execute("SELECT rounds,planned,collided,reassigned,granted,retries,empty FROM seed_daily").fetchone()
                self.assertEqual(stats,(41,82,80,58,60,1,11))
            self.assertEqual(request(99,1801)['works'],keys[:2])

    def test_filter(self):
        with sqlite3.connect(':memory:') as db:
            initialize(db)
            for keys in ([],['x'],['OA_W1']*97,[None]):
                with self.assertRaises(ValueError):
                    reserve(db,'one',dict(candidates=keys),10,set())
            self.assertEqual(reserve(db,'one',dict(candidates=['OA_W5','OA_W5','OA_W2']),10,{'OA_W5'})['works'],['OA_W5'])
