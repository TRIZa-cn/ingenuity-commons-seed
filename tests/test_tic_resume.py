import io,os,unittest,tempfile
from pathlib import Path
from unittest.mock import patch,Mock
from urllib.error import HTTPError
from scripts import tic_worker as w
from scripts.tic_budget import Budget

class Resume(unittest.TestCase):
    def test_restart(self):
        with tempfile.TemporaryDirectory() as d, patch("time.sleep"), patch("time.time",return_value=100) as clock:
            b=Budget(d)
            b.begin("one")
            fetch=Mock(return_value=dict(id="W1",private="fakeKey"))
            b.fetch("works/W1",fetch)
            b.fetch("works/W2",lambda:None)
            bad=Mock(side_effect=HTTPError("url",429,"quota",{"Retry-After":"30"},None))
            with self.assertRaises(SystemExit):b.fetch("works/W3",bad)
            b=Budget(d)
            b.begin("one")
            with self.assertRaises(SystemExit):b.fetch("works/W3",bad)
            bad.assert_called_once()
            for p in Path(d).rglob("*.json"):
                os.utime(p,(100,100))
                self.assertNotIn("fakeKey",p.read_text())
            clock.return_value=90000
            self.assertEqual(b.fetch("works/W1",fetch)["id"],"W1")
            self.assertIsNone(b.fetch("works/W2",fetch))
            fetch.assert_called_once()
            b.fetch("works/W3",lambda:dict(id="W3"))
            b.finish()
            self.assertFalse(list((Path(d)/"resume").glob("*.json")))
    def test_key(self):
        with patch.dict(os.environ,OPENALEX_API_KEY="fakeKey"),patch("urllib.request.build_opener") as op:
            op.return_value.open.return_value=io.BytesIO(b'{"id":"W1"}')
            w.http_get_json("https://api.openalex.org/works/W1")
            req=op.return_value.open.call_args.args[0]
            self.assertNotIn("fakeKey",req.full_url)
            self.assertEqual(req.get_header("Authorization"),"Bearer fakeKey")
            self.assertIsNone(op.call_args.args[0].redirect_request())
            with self.assertRaises(SystemExit):w.http_get_json("https://example.org/")
            op.return_value.open.assert_called_once()

    def test_local_batch_reuse(self):
        seed=dict(id="https://openalex.org/W981342019",title="Fixture",publication_year=2010,cited_by_count=410,referenced_works=["https://openalex.org/W981342018"])
        ref=dict(id="https://openalex.org/W981342018",title="Reference",publication_year=2009,cited_by_count=410)
        with tempfile.TemporaryDirectory() as d,patch.object(w,"REPO_ROOT",Path(d)),patch.object(w,"INBOX_ROOT",Path(d)),patch.object(w.time,"sleep"),patch.object(w,"fetch_oa_work",side_effect=[seed,ref]+[seed]*16) as f:
            args=("v-local","v-local","Chemistry & Materials",None,1,1,150)
            self.assertEqual(w.run_one_batch(*args,set())[1:],(2,1))
            self.assertEqual(w.run_one_batch(*args,set()),(None,0,0))
            self.assertGreaterEqual(f.call_count,3)
            self.assertNotIn(ref["id"],[c.args[0] for c in f.call_args_list[2:]])

    def test_meter(self):
        from scripts.tic_budget import Meter
        m = Meter()
        m.requests = 3
        for x in ("0", "0.0001", "0.001"):
            m.charge({"X-RateLimit-Cost-USD": x, "Authorization": "hidden"})
        self.assertEqual(m.report()["total_usage_usd"], "0.0011")
        m.requests += 1
        m.charge({})
        self.assertIsNone(m.report()["total_usage_usd"])
        self.assertEqual(m.report()["missing_cost"], 1)
        self.assertNotIn("hidden", str(m.report()))

    def test_rate_limit_redaction(self):
        for reason in ('requests_per_second', 'daily_budget', 'private-text'):
            with tempfile.TemporaryDirectory() as d:
                b = Budget(d)
                payload = ('{"reason":"%s","message":"private-text"}' % reason).encode()
                error = HTTPError('hidden',429,'limited',{'Retry-After':'12'},io.BytesIO(payload))
                f = Mock(side_effect=error)
                for _ in range(2):
                    with self.assertRaises(SystemExit):
                        b.fetch('work',f)
                f.assert_called_once()
                self.assertEqual(b.meter.limit['reason'],reason if reason!='private-text' else 'unknown')
                self.assertNotIn('private-text',b.stop.read_text())
                self.assertEqual(b.meter.limit['wait_seconds'],12)
