"""Local, one-use-per-batch claim records compatible with the v1 proposal."""
from pathlib import Path
import hashlib,json,os,re,secrets,tempfile


def commitment(secret, digest):
    return hashlib.sha256(f"tic-claim-v1:{secret}:{digest}".encode("ascii")).hexdigest()


def register(worker,digest,folder=None):
    if not re.fullmatch('[0-9a-f]{64}',digest) or not re.fullmatch('[a-z0-9][a-z0-9_-]{0,47}',worker):
        raise ValueError("Invalid batch or public handle")
    folder=folder or Path.home()/".tic-volunteer"/"claims"
    folder.mkdir(mode=0o700,parents=True,exist_ok=True)
    if folder.is_symlink(): raise ValueError("Invalid claims directory")
    path=folder/(digest+".json")
    if path.is_symlink(): raise ValueError("Invalid receipt")
    if not path.exists():
        secret=secrets.token_hex(16)
        rec=dict(handle=worker,batch_sha256=digest,local_secret=secret,claim_commitment=commitment(secret,digest))
        with os.fdopen(os.open(path,os.O_WRONLY|os.O_EXCL|os.O_CREAT,0o600),'w',encoding='utf-8') as stream:
            json.dump(rec,stream)
    stored=json.loads(path.read_text(encoding="utf-8"))
    if (stored["handle"]!=worker or stored["batch_sha256"]!=digest or
            stored["claim_commitment"]!=commitment(stored['local_secret'],digest)):
        raise ValueError("Existing receipt mismatch. Keep the original.")
    return stored['claim_commitment']


def doi_key(value):
    return re.sub(r'^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)','',(value or '').strip().lower())
