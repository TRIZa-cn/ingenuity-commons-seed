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

    def test_optional_doi_count(self):
        m=json.loads(self.meta.read_text())
        m["missing_doi_count"] += 1
        self.meta.write_text(json.dumps(m))
        with self.assertRaisesRegex(ValueError,"DOI"):
            read_batch(self.meta)
        del m["missing_doi_count"]
        self.meta.write_text(json.dumps(m))
        read_batch(self.meta)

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
            with patch.object(w,"_budget",w.Budget(self.root/str(id(reason)))),patch.object(w.time,"sleep"),patch.object(w.urllib.request,"urlopen",side_effect=reason),self.assertRaises(SystemExit):
                w.fetch_oa_work("W1234")

    def test_transient_urlerror_retries_and_no_429_retry(self):
        import io, urllib.error
        from unittest.mock import MagicMock
        ok_resp = MagicMock()
        ok_resp.__enter__.return_value = ok_resp
        ok_resp.headers = {}
        ok_resp.read.return_value = json.dumps({"id": "https://openalex.org/W99999"}).encode("utf-8")
        # Transient URLError fails twice, succeeds on 3rd attempt with 2 polite backoffs
        calls = [urllib.error.URLError("timed out"), urllib.error.URLError("EOF"), ok_resp]
        sleeps = []
        with patch.object(w, "_budget", w.Budget(self.root / "retry_ok")), \
             patch.object(w.time, "sleep", side_effect=sleeps.append), \
             patch.object(w.urllib.request, "urlopen", side_effect=calls) as mock_open:
            val = w.fetch_oa_work("W99999")
        self.assertEqual(val["id"], "https://openalex.org/W99999")
        self.assertEqual(mock_open.call_count, 3)
        self.assertEqual([s for s in sleeps if s > 0], [3.0, 9.0])
        # HTTP 429 must NEVER retry (call_count == 1)
        err_429 = urllib.error.HTTPError("url", 429, "limit", {}, None)
        sleeps429 = []
        with patch.object(w, "_budget", w.Budget(self.root / "no_retry_429")), \
             patch.object(w.time, "sleep", side_effect=sleeps429.append), \
             patch.object(w.urllib.request, "urlopen", side_effect=err_429) as mock_open429, \
             self.assertRaises(SystemExit):
            w.fetch_oa_work("W88888")
        self.assertEqual(mock_open429.call_count, 1)
        self.assertEqual([s for s in sleeps429 if s > 0], [])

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

    def test_local_claim_and_doi(self):
        from scripts.tic_receipt import register,doi_key
        from scripts.tic_claim_identity import compute_commitment
        folder=self.root/"claims"
        key=json.loads(self.meta.read_text())["batch_sha256"]
        proof=register("test-worker",key,folder)
        rec=json.loads((folder/(key+".json")).read_text())
        self.assertEqual(proof,compute_commitment(rec["local_secret"],key))
        self.assertEqual(proof,register("test-worker",key,folder))
        with self.assertRaises(ValueError):register("other",key,folder)
        self.assertEqual("10.1234/abc",doi_key(" HTTPS://doi.org/10.1234/ABC "))

    def test_private_fields_rejected(self):
        m=json.loads(self.meta.read_text())
        m["local_secret"]="test"
        self.meta.write_text(json.dumps(m))
        with self.assertRaises(ValueError):read_batch(self.meta)

    def test_quota_restarts_and_cache(self):
        from scripts.tic_budget import Budget,delay
        from urllib.error import HTTPError
        from unittest.mock import Mock
        self.assertEqual(delay({"Retry-After":"9","X-RateLimit-Reset":"500"},0),9)
        self.assertEqual(delay({"Retry-After":"9","X-RateLimit-Remaining-USD":"0","X-RateLimit-Reset":"500"},0),500)
        b=Budget(self.root)
        fetch=Mock(return_value={"id":"W1"})
        b.fetch("works/W1",fetch)
        self.assertEqual(Budget(self.root).fetch("works/W1",fetch)["id"],"W1")
        fetch.assert_called_once()
        fetch=Mock(side_effect=HTTPError("url",429,"limit",{},None))
        for _ in range(2):
            with self.assertRaises(SystemExit):Budget(self.root).fetch("works/W2",fetch)
        fetch.assert_called_once()

    def test_real_manifest_without_secret(self):
        import os
        with patch.object(w,"REPO_ROOT",self.root),patch.object(w,"INBOX_ROOT",self.root/"rc"),patch.object(Path,"home",return_value=self.root),patch.dict(os.environ,TIC_LOCAL_CLAIM="1"),patch.object(w.time,"sleep"),patch.object(w,"fetch_oa_work",return_value={"id":"https://openalex.org/W987654","title":"Test","publication_year":2010,"cited_by_count":400}):
            path,_,_=w.run_one_batch("v-sample","v-sample","Chemistry & Materials",None,1,1,150,set())
        m=path.with_suffix(".manifest.json")
        key=read_batch(m)[0]["batch_sha256"]
        rec=json.loads((self.root/".tic-volunteer"/"claims"/(key+".json")).read_text())
        self.assertNotIn(rec["local_secret"],m.read_text())
        self.assertEqual(rec["claim_commitment"],read_batch(m)[0]["claim_commitment"])

class Volunteer26(unittest.TestCase):
    def test_sharding(self):
        people = [f"v-{n:08x}" for n in range(100)]
        counts = {k: v for k,v in w.DOMAIN_QUOTAS.items()}
        weakest = list(counts)[:3]
        counts.update(dict.fromkeys(weakest,0))
        self.assertEqual({w.pick_domain('auto',counts,p) for p in people},set(weakest))
        self.assertEqual(w.pick_domain('Physics',counts,people[0]),'Physics')
        seeds = list(map(str,range(50)))
        orders = [w.seed_order(seeds,p,"Physics") for p in people]
        self.assertGreater(len({o[0] for o in orders}),30)
        self.assertEqual(orders[0],w.seed_order(seeds[::-1],people[0],"Physics"))
        self.assertTrue(all(sorted(o)==sorted(seeds) for o in orders))

    def test_short_names(self):
        from importlib.util import module_from_spec,spec_from_file_location
        spec = spec_from_file_location('runner',w.REPO_ROOT/'tools/tic-volunteer/run.py')
        app = module_from_spec(spec)
        spec.loader.exec_module(app)
        for alias in ('v-477d68c9','w'*48):
            name = app.output_name(alias,dict(batch_file="20261229_111010_physics.jsonl",batch_sha256="abcdef"*10))
            self.assertLessEqual(len(name+'.sha256'),48)
            self.assertIn("261229_111010", name)
