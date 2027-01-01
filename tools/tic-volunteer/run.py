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
    from tic_identity import (
        classify_worker_id,
        compute_seat_fingerprint,
        generate_actor_uid,
        generate_seat_secret,
        generate_worker_id,
    )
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
    action=parser.add_mutually_exclusive_group()
    action.add_argument("--upload",choices=["on","off","status"],help="Opt in interactively, disable or show upload consent for this ID")
    action.add_argument("--resume",action="store_true",help="Retry pending ZIPs only, without collecting")
    args=parser.parse_args()
    profile=Path.home()/".tic-volunteer"/"profile.json"
    previous=json.loads(profile.read_text("utf8")) if profile.exists() else {}
    if (args.upload or args.resume) and not (args.worker or previous.get('worker_id')):
        raise SystemExit("请先运行一轮本地模式以保存公开代号，或明确指定 --worker。")
    default=previous.get("worker_id") or generate_worker_id()
    worker=args.worker
    if worker is None and not (args.auto or args.upload or args.resume):
        worker=input(f"Public ID [Enter to reuse or generate]: ")
    worker=(worker or default).strip().lower()
    id_check=classify_worker_id(worker)
    if not id_check["valid"]:
        raise SystemExit(f"Invalid ID: {id_check['reason']}")
    from tic_submit import Outbox, exclusive
    queue=Outbox(worker)
    if args.upload:
        if args.upload=="on":
            if not sys.stdin.isatty():raise SystemExit("请由本人在交互终端确认。")
            settings_lock=exclusive(queue.root)
        queue.configure(args.upload)
        return
    lock=exclusive(queue.root)  # Hold until process exit, including worker and retry.
    auto_submit=queue.enabled()
    if args.resume or auto_submit:
        if not queue.resume():
            raise SystemExit("暂停采集。用 --resume 续交，勿重复手投。")
        if args.resume:
            print("当前代号无待续包。")
            return

    options=["auto",*DOMAIN_QUOTAS]
    for i,name in enumerate(options):
        print(i,name)
    choice=str(args.domain) if args.domain is not None else ("0" if args.auto else input("Domain number [0]: ").strip() or "0")
    if choice not in map(str,range(len(options))):
        raise SystemExit("Invalid choice")
    dirty=False
    if not previous.get("actor_uid"):
        previous["actor_uid"]=generate_actor_uid()
        dirty=True
    if not previous.get("seat_secret"):
        previous["seat_secret"]=generate_seat_secret()
        dirty=True
    if previous.get("worker_id") != worker and not args.worker:
        previous["worker_id"]=worker
        dirty=True
    if not args.worker and (
        previous.get("id_kind") != id_check["kind"]
        or previous.get("seat_fingerprint") != compute_seat_fingerprint(worker,previous["seat_secret"])
    ):
        previous["id_kind"]=id_check["kind"]
        previous["seat_fingerprint"]=compute_seat_fingerprint(worker,previous["seat_secret"])
        dirty=True
    if dirty and not args.worker:
        profile.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
        tmp=profile.with_suffix(f".{os.getpid()}.tmp")
        tmp.write_text(json.dumps(previous,indent=2),"utf8")
        try: os.chmod(tmp,0o600)
        except OSError: pass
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
    print("一轮 · 官网自动交件开启" if auto_submit else "One round, no uploads. Ctrl+C stops.")
    folder=ROOT/"atlas"/"inbox"/slugify(worker)
    before=set(folder.glob("*.manifest.json"))
    subprocess.run([sys.executable,"-B",str(ROOT/"scripts"/"tic_worker.py"),"--worker-id",worker,
                    "--contributor",worker,"--domain",options[int(choice)],"--rounds","1"],cwd=ROOT,check=True,env=dict(os.environ,TIC_LOCAL_CLAIM="1",TIC_LEASE_SEEDS="1" if args.lease else "0"))
    manifests=set(folder.glob("*.manifest.json"))-before
    if not manifests:
        print("No qualifying new records. Nothing to send.")
    for m in sorted(manifests):
        out=ROOT/output_name(worker,json.loads(m.read_text("utf8")))
        digest=pack(m,out)

        out.with_suffix(".zip.sha256").write_text(digest+"  "+out.name+"\n","ascii")
        print("Keep ~/.tic-volunteer/claims private. Do not share or commit receipts.")
        if auto_submit:
            queue.enqueue(out,digest,json.loads(m.read_bytes())['batch_sha256'])
        else:
            print("仅手交本轮结果 ZIP 到 https://triza.cn/tic/#upload，保存回执。",out.name)
            print("TIC-SUBMIT",worker,digest)
    if auto_submit and not queue.resume():
        raise SystemExit("待确认包已保留。下轮先续交或单独运行 --resume，不要手动重交。")


if __name__=="__main__":
    try:
        main()
    except (KeyboardInterrupt,EOFError):
        sys.exit("已中止，请查看本机回执与待续队列。")
    except subprocess.CalledProcessError as error:
        sys.exit(f"Round stopped ({error.returncode}). Check saved receipts before retry.")
    except (ValueError,OSError,KeyError,TypeError) as error:
        sys.exit(f"Package or local data check failed: {error}")
