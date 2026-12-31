"""Opt-in delivery of this worker's public, single-round packages only."""
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import tempfile
import urllib.request
import urllib.error
import zipfile

from tic_return import receive
from tic_frontier import RejectRedirect

ENDPOINT = "https://triza.cn/tic/"
HEX = r"[0-9a-f]{64}"


def save(path, data):
    fd, name = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)


def request(route, body, headers):
    req = urllib.request.Request(ENDPOINT + route, data=body, headers=headers)
    with urllib.request.build_opener(RejectRedirect()).open(req, timeout=25) as response:
        if response.status != 200 or response.url != ENDPOINT + route:
            raise ValueError("unexpected response")
        return json.loads(response.read(8192))


class Outbox:
    def __init__(self, worker):
        if not re.fullmatch('[a-z0-9][a-z0-9_-]{0,47}', worker):
            raise ValueError("invalid public ID")
        self.worker = worker
        self.root = Path.home()/".tic-volunteer"/"outbox-v1"/worker
        self.root.mkdir(mode=0o700, exist_ok=True, parents=True)
        if any(p.is_symlink() for p in (self.root,self.root.parent,self.root.parent.parent)):
            raise ValueError("unexpected link")
        self.flag = self.root/"consent-v1"

    def enabled(self):
        return self.flag.is_file() and not self.flag.is_symlink() and self.flag.read_bytes()==b"public-bibliography-v1"

    def configure(self, switch):
        if switch == "off":
            self.flag.unlink(missing_ok=True)
            print("自动交件已关闭，未确认包保留在本机。")
        elif switch == "on":
            print("仅本机代号", self.worker, "生效。今后每轮将把新生成的公开书目、引用、代号及认领承诺发往 https://triza.cn/tic/ 待复核。")
            print("不补交历史文件。不上传密钥、认领秘密、原稿或审稿包。限同席位滚动24小时24包。--upload off 随时关闭。")
            if not input("同意后请输入 YES，其他输入取消：").strip()=="YES":
                raise SystemExit("未更改设置。")
            save(self.flag,b"public-bibliography-v1")
            print("已开启。设置本身不发包，运行下一轮或 --resume 后生效。")
        print("自动交件", "ON" if self.enabled() else "OFF", self.worker, "待续", len(list(self.root.glob("*.zip"))))

    def enqueue(self, path, sha, batch):
        if path.is_symlink() or not re.fullmatch(HEX,sha) or not re.fullmatch(HEX,batch):
            raise ValueError("invalid queue item")
        data=path.read_bytes()
        if len(data)>262144 or hashlib.sha256(data).hexdigest()!=sha:
            raise ValueError("check original ZIP")
        if not (self.root/(sha+'.receipt.json')).exists():
            save(self.root/(sha+'.batch'),batch.encode('ascii'))
            save(self.root/(sha+'.zip'),data)

    def token(self):
        path=self.root/'seat'
        if path.is_symlink():
            raise ValueError("invalid seat")
        if not path.exists():
            if list(self.root.glob("*.receipt.json")):
                raise ValueError("Seat missing; do not switch identity")
            token=request("seat",b"",{"X-TIC-Seat":"create","X-TIC-Nonce":secrets.token_hex(24)})["token"]
            if not isinstance(token,str) or not re.fullmatch(HEX,token):
                raise ValueError("bad seat")
            save(path,token.encode("ascii"))
        value=path.read_text("ascii")
        if not re.fullmatch(HEX,value):
            raise ValueError("check seat")
        return value

    def deliver(self, path):
        h=path.stem
        if path.is_symlink() or path.stat().st_size>262144 or not re.fullmatch(HEX,h):
            raise ValueError("invalid queue")
        data=path.read_bytes()
        if hashlib.sha256(data).hexdigest()!=h:
            raise ValueError("damaged queue")
        if path.with_suffix('.batch').is_symlink():
            raise ValueError("invalid sidecar")
        batch=path.with_suffix('.batch').read_text('ascii')
        with tempfile.TemporaryDirectory() as tmp:
            package=Path(tmp)/'bundle.zip'
            package.write_bytes(data)
            m=json.loads(receive(package,h,Path(tmp)/'inbox',expected_worker=self.worker).read_bytes())
        if not m['batch_file'].endswith('.jsonl') or not re.fullmatch(HEX,batch):
            raise ValueError("invalid public batch")
        if not m.get("claim_commitment") or m['batch_sha256']!=batch or m['contributor']!=self.worker:
            raise ValueError("identity changed")
        if not self.enabled():
            raise ValueError("revoked")
        token=self.token()
        if not self.enabled():
            raise ValueError("revoked")
        r=request('submit-zip',data,{'Content-Type':'application/zip','Authorization':'Bearer '+token,'X-TIC-SHA256':h})
        if not isinstance(r,dict) or r['sha256']!=h or r['batch_sha256']!=batch or r['worker_id']!=self.worker or r['status'] not in ('pending','recorded'):
            raise ValueError("receipt mismatch")
        keep={k:r[k] for k in ('sha256','batch_sha256','worker_id','status')}
        for k in ('received','nodes','edges','candidate_nodes','candidate_edges','accepted_nodes','accepted_edges'):
            if type(r.get(k)) is int:keep[k]=r[k]
        save(self.root/(h+'.receipt.json'),json.dumps(keep,ensure_ascii=False).encode())
        print('官网回执',h,r['status'],'仅代表收件或已有记录。')
        path.unlink()
        path.with_suffix('.batch').unlink(missing_ok=True)

    def resume(self):
        if not self.enabled():
            raise SystemExit("未开启自动交件，未发送。")
        for p in sorted(self.root.glob("*.zip"),key=lambda x:x.lstat().st_mtime_ns)[:24]:
            try:
                done=self.root/(p.stem+'.receipt.json')
                if done.exists():
                    r=json.loads(done.read_bytes())
                    if r['sha256']!=p.stem or r['worker_id']!=self.worker or r['batch_sha256']!=p.with_suffix('.batch').read_text('ascii') or r['status'] not in ('pending','recorded'):
                        raise ValueError('receipt mismatch')
                    p.unlink()
                    p.with_suffix('.batch').unlink(missing_ok=True)
                    continue
                self.deliver(p)
            except urllib.error.HTTPError as exc:
                print("HTTP",exc.code,{403:"席位失效，请联系协调人，不自动换席。",429:"请稍后再试，保留固定席位。",422:"格式冲突，请核对原包。"}.get(exc.code,"暂未收到回执。"))
                return False
            except (ValueError, KeyError, TypeError, OSError, EOFError, zipfile.BadZipFile, StopIteration):
                print("包或回执待核，请保留原件。")
                return False
        return not any(self.root.glob('*.zip'))


def exclusive(root):
    f=open(root/'single.lock','a+b')
    try:
        if os.name=='nt':
            import msvcrt
            if not f.tell(): f.write(b'0');f.flush()
            f.seek(0)
            msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
        else:
            import fcntl
            fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except OSError:
        f.close()
        raise SystemExit('本代号有运行中的进程，请勿并发。') from None
    return f
