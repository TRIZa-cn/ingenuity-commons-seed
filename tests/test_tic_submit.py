"""Offline tests, no production delivery and no OpenAlex calls."""
import sys, hashlib,json,tempfile,zipfile,unittest,os
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import tic_submit as u


class Delivery(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        h=patch.object(Path,'home',return_value=Path(self.tmp.name))
        h.start();self.addCleanup(h.stop)
        self.q=u.Outbox('v-test')
        self.path=Path(self.tmp.name)/'TIC-test.zip'
        self.sha=hashlib.sha256(b'example').hexdigest()
        self.path.write_bytes(b'example')
        self.batch='b'*64
        self.rc=dict(status='pending',worker_id='v-test',sha256=self.sha,batch_sha256=self.batch)
        self.client={'token':'a'*64}

    def enable(self):
        with patch('builtins.input',return_value='YES'):
            self.q.configure("on")

    def test_optin(self):
        with patch.object(u,'request') as http,patch('builtins.input',return_value=''):
            self.assertRaises(SystemExit,self.q.configure,'on')
            self.assertFalse(self.q.enabled())
            self.assertRaises(SystemExit,self.q.resume)
            self.enable()
            self.assertFalse(u.Outbox('v-other').enabled())
            self.q.configure('off')
            self.assertFalse(self.q.enabled())
            http.assert_not_called()

    def test_restart(self):
        self.enable()
        self.q.enqueue(self.path,self.sha,self.batch)
        with patch.object(u,'receive') as read,patch.object(u,'request',side_effect=[self.client,TimeoutError(),dict(self.rc,sha256='1'*64),self.rc]) as http:
            read.return_value.read_bytes.return_value=json.dumps(dict(batch_file='test.jsonl',claim_commitment='c'*64,contributor='v-test',batch_sha256=self.batch)).encode()
            self.assertFalse(self.q.resume())
            self.assertFalse(u.Outbox('v-test').resume())
            self.assertTrue(u.Outbox('v-test').resume())
            self.q.enqueue(self.path,self.sha,self.batch)
            self.assertTrue(self.q.resume())
            self.assertEqual([a.args[0] for a in http.call_args_list],['seat']+['submit-zip']*3)
            self.assertEqual(len({a.args[2]['Authorization']for a in http.call_args_list[1:]}),1)
            self.assertEqual(len(list(self.q.root.glob('*.receipt.json'))),1)

    def test_untrusted(self):
        self.enable()
        self.q.enqueue(self.path,self.sha,self.batch)
        with patch.object(u,'request')as http:
            self.assertFalse(self.q.resume())
            next(self.q.root.glob('*.zip')).write_bytes(b'changed')
            self.assertFalse(self.q.resume())
            self.q.configure("off")
            self.assertRaises(SystemExit,self.q.resume)
            http.assert_not_called()

    def test_redirect(self):
        self.assertRaises(ValueError,u.RejectRedirect().redirect_request,None,None,None,None,None,None)
