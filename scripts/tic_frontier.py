"""Optional anonymous seed coordination. Never forward API keys or batch contents."""
import json
import os
import re
import secrets
import time
import urllib.request
from pathlib import Path


def reserve(candidates):
    keys = [k for k in candidates if re.fullmatch(r"OA_W[0-9]{1,18}", k)][:96]
    if not keys:
        return []
    seat = Path.home()/".tic-volunteer"/"frontier-id"
    seat.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    if not seat.exists():
        try:
            with os.fdopen(os.open(seat,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600),"w") as f:
                f.write(secrets.token_hex(32))
        except FileExistsError:
            pass
    token = seat.read_text('ascii')
    if not re.fullmatch('[0-9a-f]{64}', token):
        raise ValueError("Check local frontier-id")
    req = urllib.request.Request("https://triza.cn/tic/frontier", data=json.dumps(dict(candidates=keys)).encode(),
        headers={'Content-Type':'application/json','X-TIC-Client':token})
    with urllib.request.build_opener(RejectRedirect()).open(req, timeout=8) as response:
        reply=json.loads(response.read(4096))
    chosen=reply['works']
    if (not isinstance(chosen,list) or len(chosen)>2 or any(k not in keys for k in chosen)
            or type(reply['expires'])!=int or reply['expires']<=time.time()+30):
        raise ValueError("Invalid or expired lease")
    return list(dict.fromkeys(chosen))


class RejectRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args):
        raise ValueError("Unexpected redirect during seed reservation")
