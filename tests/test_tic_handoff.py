import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from scripts import tic_worker as w
from scripts.tic_return import pack,receive,read_batch


class Handoff(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root=Path(t.name)
        def fetch(work_id,mailto=None):
            ref=work_id.endswith("/W12345")
            return {"doi":"10.1002/(sici)<22::test>3.0","id":"https://openalex.org/"+("W12345" if ref else "W54321"),
                    "referenced_works":[] if ref else ["https://openalex.org/W12345"],
                    "publication_year":2000 if ref else 2001,"title":"Example 试填",
                    "cited_by_count":300,"authorships":[{"author":{"display_name":"Example"}}]}
        with patch.object(w,"fetch_oa_work",fetch),patch.object(w,"INBOX_ROOT",self.root),patch.object(w,"REPO_ROOT",self.root),patch.object(w.time,"sleep"):
            self.path,n,e=w.run_one_batch("test-worker","test","Chemistry & Materials",None,1,1,150,set())
        self.assertEqual((n,e),(2,1))
        self.meta=self.path.with_suffix(".manifest.json")

    def test_round_trip(self):
        archive=self.root/"result.zip"
        sha=pack(self.meta,archive)
        out=receive(archive,sha,self.root/"incoming")
        self.assertEqual(out,receive(archive,sha,self.root/"incoming"))
        self.assertEqual(read_batch(out),read_batch(self.meta))
        self.assertIsInstance(read_batch(out)[1][0]["authors"],str)
        with self.assertRaises(ValueError):
            receive(archive,"0"*64,self.root/"invalid")

    def test_exact_bytes(self):
        self.path.write_bytes(self.path.read_bytes().replace(b"\n",b"\r\n"))
        with self.assertRaisesRegex(ValueError,"SHA"):
            read_batch(self.meta)

    def test_independent_gate(self):
        m=json.loads(self.meta.read_text())
        data=[json.loads(line) for line in self.path.read_bytes().splitlines()]
        data[0]["data"]["cited_by_count"]=0
        self.path.write_bytes("\n".join(map(json.dumps,data)).encode())
        m["batch_sha256"]=hashlib.sha256(self.path.read_bytes()).hexdigest()
        self.meta.write_text(json.dumps(m))
        with self.assertRaisesRegex(ValueError,"threshold"):
            read_batch(self.meta)

    def test_quota(self):
        nodes,_,counts=w.load_existing_state()
        self.assertEqual(len(nodes),sum(counts.values()))
        self.assertEqual(sum(w.DOMAIN_QUOTAS.values()),10000)
        self.assertEqual(w.pick_domain("Biology & Medicine",counts),"Biology & Med")
        self.assertEqual(w.pick_domain("Engineering & Hardware",counts),"Hardware")
        with self.assertRaises(ValueError):
            w.pick_domain("unknown",counts)
