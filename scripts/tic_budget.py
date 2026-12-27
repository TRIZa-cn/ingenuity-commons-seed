"""Per-installation cache. No background retries or credentials in filenames."""
import hashlib,json,os,time,urllib.error
from pathlib import Path
from decimal import Decimal, InvalidOperation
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


def limited_reason(exc):
    """Keep only documented categories, never response text or account details."""
    known = ("requests_per_second", "daily_budget", "broad_boolean_query",
             "wide_or_filter", "semantic_search")
    try:
        data = json.loads(exc.read(8192))
        if isinstance(data, dict) and data.get("reason") in known:
            return data["reason"]
    except (OSError, ValueError, AttributeError, RecursionError):
        pass
    return "unknown"


class Meter:
    """Per-attempt aggregate only. Never log URLs, headers or identity."""
    def __init__(self):
        self.requests = self.known = self.cache = self.resume = 0
        self.usd = Decimal("0")
        self.limit = None

    def charge(self, headers):
        try:
            amount = Decimal(str((headers or {}).get("X-RateLimit-Cost-USD")))
            if amount.is_finite() and amount >= 0:
                self.known += 1
                self.usd += amount
        except InvalidOperation:
            pass

    def report(self):
        return dict(limit=self.limit, requests=self.requests, cache_hits=self.cache, resumed=self.resume,
                    missing_cost=self.requests-self.known, known_usage_usd=str(self.usd),
                    total_usage_usd=str(self.usd) if self.known == self.requests else None)


class Budget:
    def __init__(self, folder):
        self.folder=Path(folder)
        self.stop=self.folder/"paused.json"
        self.last=0
        self.meter=Meter()
        self.checkpoint=None
        self.done={}

    def begin(self, scope):
        self.meter=Meter()
        self.checkpoint=self.folder/"resume"/(hashlib.sha256(scope.encode()).hexdigest()+".json")
        self.done=json.loads(self.checkpoint.read_text("utf8")) if self.checkpoint.exists() else {}

    def remember(self,key,value):
        if self.checkpoint:
            self.done[key]=value
            self.checkpoint.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
            tmp=self.checkpoint.with_suffix(f".{os.getpid()}.tmp")
            tmp.write_text(json.dumps(self.done),"utf8")
            os.replace(tmp,self.checkpoint)
        return value

    def finish(self):
        if self.checkpoint:
            self.checkpoint.unlink(missing_ok=True)
        self.checkpoint=None
        self.done={}

    def fetch(self,url,request):
        key=hashlib.sha256(url.split("?")[0].encode()).hexdigest()
        if key in self.done:
            self.meter.resume += 1
            return self.done[key]
        path=self.folder/(key+".json")
        self.folder.mkdir(mode=0o700,parents=True,exist_ok=True)
        if path.exists() and time.time()-path.stat().st_mtime<86400:
            self.meter.cache += 1
            return self.remember(key,json.loads(path.read_text("utf8")))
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
            self.meter.limit = dict(reason=limited_reason(exc), wait_seconds=seconds or None)
            self.stop.write_text(json.dumps(dict(until=now+seconds if seconds else None,
                                                **self.meter.limit)), "ascii")
            note=f"wait at least {seconds}s" if seconds else "unknown reset; manual review required"
            raise SystemExit("OpenAlex HTTP 429. Stopped without retry; "+note) from None
        if result:
            safe={k:result.get(k) for k in ("id","doi","title","publication_year","authorships","cited_by_count","primary_topic","referenced_works","is_retracted")}
            tmp=path.with_suffix(f".{os.getpid()}.tmp")
            tmp.write_text(json.dumps(safe),"utf8")
            os.replace(tmp,path)
        return self.remember(key,safe if result else None)
