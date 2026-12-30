"""Run one small batch. No Git or account credentials required."""
from pathlib import Path
import hashlib,os
import re,argparse,json,secrets
import subprocess
import sys

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/"scripts"))


def output_name(worker, meta):
    # Keep the SHA companion under 48 ASCII characters, including the suffix.
    short = worker if len(worker) <= 10 else hashlib.sha256(worker.encode()).hexdigest()[:10]
    stamp = meta["batch_file"][2:15]
    return f"TIC-{short}-{stamp}-{meta['batch_sha256'][:6]}.zip"


def main():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    for line in (ROOT/"SHA256SUMS.txt").read_text("ascii").splitlines():
        digest,name=line.split("  ",1)
        if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=digest:
            raise SystemExit("Checksum mismatch: "+name)
    from tic_worker import DOMAIN_QUOTAS,slugify
    from tic_return import pack
    if "--check" in sys.argv:
        print("PASS offline package verification")
        return
    if "--plan" in sys.argv:
        print((ROOT/"PLAN.md").read_text("utf-8"))
        return
    parser=argparse.ArgumentParser()
    parser.add_argument("--worker")
    parser.add_argument("--domain",choices=range(len(DOMAIN_QUOTAS)+1),type=int)
    parser.add_argument("--lease", action="store_true", help="Reserve up to two public seed IDs on triza.cn for 30 minutes")
    parser.add_argument("--auto",action="store_true")
    parser.add_argument("--key",action="store_true")
    args=parser.parse_args()
    profile=Path.home()/".tic-volunteer"/"profile.json"
    previous=json.loads(profile.read_text("utf8")) if profile.exists() else {}
    default=previous.get("worker_id") or "v-"+secrets.token_hex(4)
    worker=args.worker
    if worker is None and not args.auto:
        worker=input(f"Public ID [Enter to reuse or generate]: ")
    worker=(worker or default).strip().lower()
    if not re.fullmatch("[a-z0-9][a-z0-9_-]{0,47}",worker):
        raise SystemExit("Invalid ID")
    options=["auto",*DOMAIN_QUOTAS]
    for i,name in enumerate(options):
        print(i,name)
    choice=str(args.domain) if args.domain is not None else ("0" if args.auto else input("Domain number [0]: ").strip() or "0")
    if choice not in map(str,range(len(options))):
        raise SystemExit("Invalid choice")
    if previous.get("worker_id") != worker:
        profile.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
        previous["worker_id"]=worker
        tmp=profile.with_suffix(f".{os.getpid()}.tmp")
        tmp.write_text(json.dumps(previous),"utf8")
        os.replace(tmp,profile)
    print("Public ID:",worker, "Domain:",options[int(choice)],flush=True)
    if args.key:
        import getpass,warnings
        if not sys.stdin.isatty():
            raise SystemExit("Use an interactive terminal for private input.")
        with warnings.catch_warnings():
            warnings.simplefilter("error",getpass.GetPassWarning)
            try:
                key=getpass.getpass("Private OpenAlex key (hidden): ").strip()
            except getpass.GetPassWarning:
                raise SystemExit("Hidden input unavailable.") from None
        if not key:
            raise SystemExit("No key entered.")
        os.environ["OPENALEX_API_KEY"]=key
    if args.lease: print("Sharing candidate work IDs and anonymous seat with triza.cn for this round.")
    print("One round, no uploads. Ctrl+C stops.")
    folder=ROOT/"atlas"/"inbox"/slugify(worker)
    before=set(folder.glob("*.manifest.json"))
    subprocess.run([sys.executable,"-B",str(ROOT/"scripts"/"tic_worker.py"),"--worker-id",worker,
                    "--contributor",worker,"--domain",options[int(choice)],"--rounds","1"],cwd=ROOT,check=True,env=dict(os.environ,TIC_LOCAL_CLAIM="1",TIC_LEASE_SEEDS="1" if args.lease else "0"))
    manifests=set(folder.glob("*.manifest.json"))-before
    if not manifests:
        print("No qualifying new records. Nothing to send.")
    for m in manifests:
        out=ROOT/output_name(worker,json.loads(m.read_text("utf8")))
        digest=pack(m,out)
        out.with_suffix(".zip.sha256").write_text(digest+"  "+out.name+"\n","ascii")
        print("Keep ~/.tic-volunteer/claims private. Do not share or commit receipts.")
        print("Upload ONLY", out.name, "to https://triza.cn/tic/#upload and save the receipt. Submit once.")
        print("仅提交结果包",out.name,"到 https://triza.cn/tic/#upload 或将本包和下行交给邀请人。请勿重复交件。")
        print("TIC-SUBMIT",worker,digest)


if __name__=="__main__":
    try:
        main()
    except (KeyboardInterrupt,EOFError):
        sys.exit("Cancelled. No upload was attempted.")
    except subprocess.CalledProcessError as error:
        sys.exit(f"Round stopped ({error.returncode}). Nothing was uploaded.")
    except (ValueError,OSError) as error:
        sys.exit(f"Package or local data check failed: {error}")
