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

    def test_signed_seat_enforcement(self):
        archive=self.root/"result.zip"
        sha=pack(self.meta,archive)
        with self.assertRaisesRegex(ValueError,"sender"):
            receive(archive,sha,self.root/"incoming",expected_worker="other")
        self.assertFalse((self.root/"incoming").exists())

    def test_isolated_branch(self):
        import subprocess
        import os
        bare=self.root/"test.git"
        home=self.root/"working"
        home.mkdir()
        def git(*args):
            return subprocess.check_output(["git",*args],cwd=home,stderr=subprocess.DEVNULL)
        with patch.dict(os.environ,dict(GIT_AUTHOR_NAME="Example",GIT_AUTHOR_EMAIL="test@example.org",
                                       GIT_COMMITTER_NAME="Example",GIT_COMMITTER_EMAIL="test@example.org")):
            git("init","--bare","-b","main",str(bare))
            git("init","-b","main")
            git("remote","add","origin",str(bare))
            git("commit","--allow-empty","-m","base")
            git("push","origin","main")
            (home/"note").write_text("keep staged")
            git("add","note")
            before=git("status","--porcelain","-b")
            p=home/"atlas/inbox/test_worker"/self.path.name
            p.parent.mkdir(parents=True)
            p.write_bytes(self.path.read_bytes())
            p.with_suffix(".manifest.json").write_bytes(self.meta.read_bytes())
            with patch.object(w,"REPO_ROOT",home):
                w.push_worker_branch("test-worker",p)
            self.assertEqual(git("status","--porcelain","-b","--","note"),before)
            self.assertEqual(len(git("--git-dir="+str(bare),"ls-tree","-r","--name-only","worker/test_worker").splitlines()),2)

    def test_cli_refuses_unbound_or_different_worker(self):
        import subprocess,sys
        z=self.root/"batch.zip"
        argv=[sys.executable,"-B","scripts/tic_return.py",str(z),pack(self.meta,z)]
        for extra,needle in [([],b"--expected-worker"),(["--expected-worker","other"],b"sender")]:
            proc=subprocess.run(argv+extra,capture_output=True)
            self.assertEqual(proc.returncode,2)
            self.assertIn(needle,proc.stderr)
            self.assertNotIn(b"Traceback",proc.stderr)

    def test_network_failure_is_not_zero(self):
        import urllib.error
        for reason in (TimeoutError(),urllib.error.HTTPError("url",429,"limit",{},None),
                       urllib.error.HTTPError("url",503,"gateway",{},None)):
            with patch.object(w.urllib.request,"urlopen",side_effect=reason),self.assertRaises(SystemExit):
                w.fetch_oa_work("W1234")

    def test_seams_do_not_count_islands_or_reverse_time(self):
        from scripts.tic_seam_check import review
        base={"nodes":[{"id":"old","year":1999}]}
        self.assertEqual(len(review(base,self.meta)["disconnected"]),2)
        base["nodes"][0]["id"]="OA_W12345"
        self.assertEqual(review(base,self.meta)["connected"],1)
        base["nodes"][0]["year"]=2022
        report=review(base,self.meta)
        self.assertEqual(report["connected"],0)
        self.assertEqual(len(report["invalid_edges"]),1)
