"""Per-installation cache. No background retries or credentials in filenames."""
import hashlib,json,os,time,urllib.error
from pathlib import Path
from email.utils import parsedate_to_datetime


def delay(headers, now):
    h=headers or {}
    raw=h.get("Retry-After")
    try:
        retry=int(raw)
    except (ValueError,TypeError):
        try: retry=int(parsedate_to_datetime(raw).timestamp()-now)+1 if raw else 0
        except (ValueError,TypeError,OverflowError):retry=0
    try:
        exhausted=float(h.get("X-RateLimit-Remaining-USD",h.get("X-RateLimit-Remaining","1")))<=0
        reset=int(h.get("X-RateLimit-Reset","0")) if exhausted else 0
    except (ValueError,TypeError):reset=0
    return max(0,retry,reset)


class Budget:
    def __init__(self, folder):
        self.folder=Path(folder)
        self.stop=self.folder/"paused.json"
        self.last=0

    def fetch(self,url,request):
        key=hashlib.sha256(url.split("?")[0].encode()).hexdigest()
        path=self.folder/(key+".json")
        self.folder.mkdir(mode=0o700,parents=True,exist_ok=True)
        if path.exists() and time.time()-path.stat().st_mtime<86400:
            return json.loads(path.read_text("utf8"))
        if self.stop.exists():
            until=json.loads(self.stop.read_text("ascii"))["until"]
            if until is None or time.time()<until:
                raise SystemExit("OpenAlex paused. Check the usage page and README before resuming.")
        time.sleep(max(0,1.1-(time.monotonic()-self.last)))
        self.last=time.monotonic()
        try:
            result=request()
        except urllib.error.HTTPError as exc:
            if exc.code!=429:raise
            now=time.time()
            seconds=delay(exc.headers,now)
            self.stop.write_text(json.dumps({"until":now+seconds if seconds else None}),"ascii")
            note=f"wait at least {seconds}s" if seconds else "unknown reset; manual review required"
            raise SystemExit("OpenAlex HTTP 429. Stopped without retry; "+note) from None
        if result:
            safe={k:result.get(k) for k in ("id","doi","title","publication_year","authorships","cited_by_count","primary_topic","referenced_works","is_retracted")}
            tmp=path.with_suffix(f".{os.getpid()}.tmp")
            tmp.write_text(json.dumps(safe),"utf8")
            os.replace(tmp,path)
        return result
