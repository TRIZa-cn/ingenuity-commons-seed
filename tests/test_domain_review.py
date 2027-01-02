import json, os, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from scripts import tic_worker as w

CYBER = 'Cybersecurity'


class Guard(unittest.TestCase):
    def test_snapshot(self):
        nodes,_,_ = w.load_existing_state()
        self.assertEqual(w.review_domain(nodes["OA_W1536550071"],CYBER),["Physics"])
        self.assertEqual(w.review_domain(nodes["OA_W1563405664"],CYBER),["Biology & Med"])
        self.assertIsNone(w.review_domain(nodes["OA_W2051051926"],CYBER))
        self.assertIsNone(w.review_domain(nodes["OA_W1536550071"],"Physics"))

    def test_topic(self):
        n=dict(title="Example",field_hint="Medicine")
        self.assertEqual(w.review_domain(n,CYBER),["Biology & Med"])
        self.assertIsNone(w.review_domain(n,CYBER,{"subfield":{"display_name":"Computer Security"}}))
        self.assertIsNone(w.review_domain(dict(title="Quantum key distribution",field_hint="Physics and Astronomy"),CYBER))
        self.assertEqual(w.review_domain(dict(title="A single quantum cannot be cloned"),CYBER),["Physics"])

    def test_before_lease_and_after_fetch(self):
        nodes={"OA_W111111":dict(id="OA_W111111",title="Superfluid helium",domain=CYBER),
               "OA_W222222":dict(id="OA_W222222",title="Existing physics",domain="Physics",year=1990)}
        def work(i,title,refs=()):
            return dict(id="https://openalex.org/W"+str(i),title=title,publication_year=2010,
                        cited_by_count=300,referenced_works=["https://openalex.org/W"+str(j) for j in refs])
        data=[work(333333,"Cosmic strings",[123456]),work(444444,"Information security",[555555,222222,666666]),
              work(555555,"Platelet aggregation"),work(666666,"Phishing detection")]
        with tempfile.TemporaryDirectory() as d, patch.object(w,"REPO_ROOT",Path(d)),patch.object(w,"INBOX_ROOT",Path(d)/"inbox"),patch.object(w.time,"sleep"),patch.object(w,"EXTRA_SEEDS",{CYBER:["a","b"]}),patch.object(w,"load_existing_state",return_value=(nodes,set(),{CYBER:2})),patch.dict(os.environ,TIC_LEASE_SEEDS="1",TIC_LOCAL_CLAIM="0"),patch("scripts.tic_frontier.reserve",side_effect=lambda x:x) as lease,patch.object(w,"fetch_oa_work",side_effect=data) as fetch:
            path,n,e=w.run_one_batch("v-unit","v-unit",CYBER,None,1,4,150,set())
            self.assertNotIn("OA_W111111",lease.call_args.args[0])
            self.assertEqual((fetch.call_count,n,e),(4,2,2))
            raw=path.read_text()
            self.assertNotIn("555555",raw)
            self.assertIn("OA_W222222",raw)
            self.assertEqual(nodes["OA_W222222"]["domain"],"Physics")
            records=[json.loads(p.read_text()) for p in Path(d,"atlas/domain-review").rglob("*.json")]
            self.assertEqual(len(records),3)
            self.assertEqual(next(x["citing"] for x in records if x["role"]=="reference"),"OA_W444444")

    def test_archive_isolation(self):
        from scripts.tic_return import pack
        from scripts.tic_domain_review import audit
        import hashlib
        with tempfile.TemporaryDirectory() as d:
            dest=Path(d)/"v_unit"
            dest.mkdir()
            files=[]
            for i,year in enumerate([2010,2009]):
                node=dict(id=f"OA_W{100+i}",year=year,title="Superfluid helium",authors="A",
                          cited_by_count=300,doi=None,domain=CYBER,submitted_by="v-unit",
                          evidence_tier="E0_swarm_worker",lod=3,summary="test")
                rows=[dict(record_type="node",data=node)]
                if not i:
                    rows.append(dict(record_type="edge",data=dict(source="OA_W100",target="OA_W101",
                        relation="cites_landmark",submitted_by="v-unit",evidence_tier="E0_swarm_worker")))
                data="".join(json.dumps(row)+"\n" for row in rows).encode()
                (dest/f"{i}.jsonl").write_bytes(data)
                m=dest/f"{i}.manifest.json"
                m.write_text(json.dumps(dict(schema="tic.swarm_inbox_batch.v1",worker_id="v-unit",
                    domain=CYBER,batch_file=f"{i}.jsonl",batch_sha256=hashlib.sha256(data).hexdigest(),
                    new_nodes=1,new_edges=1-i)))
                files.append(dest/f"TIC-{i}.zip")
                pack(m,files[-1])
            bad=dest/"TIC-bad.zip"
            bad.write_bytes(b"bad zip")
            r=audit(files+[files[0],bad])
            self.assertEqual(len(r["batches"]),2)
            self.assertEqual(len(r["rejected"]),1)
            self.assertEqual(r["batches"][0]["check_edges"][0]["reason"],"inverted")
            self.assertEqual(r["batches"][1]["check_domain"][0]["suggested"],["Physics"])

class MixedFrontier(unittest.TestCase):
    def test_math_crossing(self):
        for title in ['Mémoire sur les nombres premiers.', 'The n-th Prime', 'Example']:
            node=dict(title=title,field_hint='Mathematics')
            self.assertIn('Math & GameTheory',w.review_domain(node,CYBER))
            self.assertIsNone(w.review_domain(node,'Math & GameTheory'))
        self.assertIsNone(w.review_domain(dict(title='BotHunter',field_hint='Mathematics'),CYBER))
    def test_mixed(self):
        for title,target in [('Superconducting detector','Physics'),('Financial ratios','Humanities, Education & Policy'),
                             ('Mining association rules','Computing & AI'),('DRAMsim','Hardware')]:
            node=dict(title=title,domain=CYBER)
            self.assertEqual(w.review_domain(node,CYBER),[target])
            self.assertEqual(node['domain'],CYBER)
