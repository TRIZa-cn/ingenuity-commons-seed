"""Local Byline adapter candidate. Emits requests only, never posts an artifact."""

import argparse, json, os, secrets, re, time
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from phase1_log import (
    sha,
    signed,
    salted,
    chain,
    b64,
    valid_pow,
    metadata,
    check_sig,
    utc,
    ZERO,
    META,
    subset,
)


def prepare(content, seat, secret, prev=ZERO, bits=16):
    if not 16 <= bits <= 22 or not re.fullmatch("[0-9a-f]{64}", secret):
        raise ValueError("bad configuration")
    # Lab policy: a single brief, explicitly reviewed synthetic statement.
    text = content.decode().strip()
    if (
        not text
        or len(text) > 160
        or re.search(
            r"@|[\r\n]|[0-9a-fA-F]{32,}|(?i:bearer |private key|sk-|ghp_|password|secret|token|api.key)|\d{10}",
            text,
        )
    ):
        raise ValueError("local DLP stop")
    key = Ed25519PrivateKey.from_private_bytes(
        bytes.fromhex(sha(("tic-seat-ed25519-v1:seed:" + seat + ":" + secret).encode()))
    )
    p = dict(
        schema="tic.commit_payload.v1.2.1",
        seat_id=seat,
        byline_version="1.2.1",
        intent_class="idea_milestone",
        artifact_scope="paper",
        study_bucket_hash=None,
        prev_chain_hash=prev,
        client_created_utc=utc(time.time()),
        content_sha256=sha(content),
    )
    salt = secrets.token_hex(32)
    a = dict(
        schema="tic.commit_auth.v1.2.1",
        **subset(p, META),
        seat_pubkey_b64=b64(key.public_key().public_bytes_raw()),
        salted_commitment_sha256=salted(p, salt),
        nonce=secrets.token_hex(16)
    )
    a["chain_hash"] = chain(a)
    metadata(a)
    n = 0
    while not valid_pow(a, n, bits):
        n += 1
    a["request_timestamp_utc"] = utc(time.time())
    req = dict(
        a,
        schema="tic.commit_request.v1.2.1",
        seat_sig_b64=b64(key.sign(signed("REQ", a))),
        pow_nonce_u64=n,
    )
    return dict(commit_payload=p, salt_hex=salt, request=req)


def dryrun(record, content):
    p = record["commit_payload"]
    r = record["request"]
    if not (
        sha(content) == p["content_sha256"]
        and subset(p, META) == subset(r, META)
        and salted(p, record["salt_hex"]) == r["salted_commitment_sha256"]
        and chain(r) == r["chain_hash"]
    ):
        raise ValueError("vault mismatch")
    a = dict(r)
    sig = a.pop("seat_sig_b64")
    a.pop("pow_nonce_u64")
    a["schema"] = "tic.commit_auth.v1.2.1"
    check_sig(a["seat_pubkey_b64"], "REQ", a, sig)


def save(record, content, folder):
    created = False
    try:
        folder.mkdir(mode=0o700, parents=True)
        created = True
    except FileExistsError:
        pass
    if not folder.is_dir() or folder.is_symlink():
        raise ValueError("private vault required")
    if os.name == "nt":
        # Restrict newly created directories only. Never alter an existing ACL.
        import subprocess

        program = """
$ErrorActionPreference='Stop'
$p=$env:TIC_VAULT_PATH
if ((Get-Item -LiteralPath $p).Attributes -band [IO.FileAttributes]::ReparsePoint) {throw "Reparse path"}
$s=[Security.Principal.WindowsIdentity]::GetCurrent().User
$a=[IO.Directory]::GetAccessControl($p)
if ($env:TIC_NEW_VAULT -eq '1') {
 $a=[Security.AccessControl.DirectorySecurity]::new()
 $a.SetAccessRuleProtection($true,$false)
 $a.SetOwner($s)
 $a.SetAccessRule([Security.AccessControl.FileSystemAccessRule]::new($s,'FullControl','ContainerInherit,ObjectInherit','None','Allow'))
 [IO.Directory]::SetAccessControl($p,$a)
}
$a=[IO.Directory]::GetAccessControl($p)
if (!$a.AreAccessRulesProtected -or $a.GetOwner([Security.Principal.SecurityIdentifier]).Value -ne $s.Value) {throw "Unprotected or not owned"}
$ok=$false
foreach($r in $a.GetAccessRules($true,$true,[Security.Principal.SecurityIdentifier])) {
 if($r.AccessControlType -eq 'Allow'){
  if ($r.IdentityReference.Value -ne $s.Value) {throw "Unexpected trustee"}
  if ($r.InheritanceFlags -band [Security.AccessControl.InheritanceFlags]::ObjectInherit) {$ok=$true}
 }
}
if(!$ok){throw "Missing object inheritance"}
"""
        shell = (
            Path(os.environ["SystemRoot"])
            / "System32/WindowsPowerShell/v1.0/powershell.exe"
        )
        subprocess.run(
            [str(shell), "-NoProfile", "-NonInteractive", "-Command", program],
            check=True,
            timeout=15,
            env=dict(
                os.environ,
                TIC_VAULT_PATH=str(folder.absolute()),
                TIC_NEW_VAULT=str(int(created)),
            ),
        )
    elif (
        folder.is_symlink()
        or folder.stat().st_uid != os.getuid()
        or folder.stat().st_mode & 0o077
    ):
        raise ValueError("private vault required")
    path = folder / (record["request"]["chain_hash"] + ".json")
    with os.fdopen(
        os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w"
    ) as f:
        json.dump(record, f)
        f.flush()
        os.fsync(f.fileno())
    dryrun(json.loads(path.read_bytes()), content)
    return path


def reveal(record, receipt, secret, uri, confirm):
    p = record["commit_payload"]
    r = record["request"]
    leaf = receipt["leaf_obj"]
    if leaf["chain_hash"] != r["chain_hash"] or leaf["seat_id"] != p["seat_id"]:
        raise ValueError("wrong receipt")
    key = Ed25519PrivateKey.from_private_bytes(
        bytes.fromhex(
            sha(("tic-seat-ed25519-v1:seed:" + p["seat_id"] + ":" + secret).encode())
        )
    )
    if b64(key.public_key().public_bytes_raw()) != r["seat_pubkey_b64"]:
        raise ValueError("wrong seat")
    preview = dict(
        commit_payload=p,
        salt_hex=record["salt_hex"],
        content_uri=uri,
        commit_id=receipt["commit_id"],
        log_index=leaf["log_index"],
        seat_id=p["seat_id"],
        salted_commitment_sha256=r["salted_commitment_sha256"],
    )
    if not confirm(preview):
        raise ValueError("reveal cancelled")
    ts = utc(time.time())
    ack = dict(
        patent_novelty_cleared=True,
        double_blind_cleared=True,
        public_irreversible_understood=True,
        ack_utc=ts,
    )
    a = dict(
        schema="tic.reveal_auth.v1.2.1",
        **subset(
            preview, "seat_id commit_id log_index salted_commitment_sha256 content_uri"
        ),
        reveal_gate_ack=ack,
        reveal_timestamp_utc=ts,
        nonce=secrets.token_hex(16)
    )
    return dict(
        a,
        schema="tic.reveal_request.v1.2.1",
        commit_payload=p,
        salt_hex=record["salt_hex"],
        seat_sig_b64=b64(key.sign(signed("REVEAL", a))),
    )


if __name__ == "__main__":
    import getpass, sys

    parser = argparse.ArgumentParser()
    parser.add_argument(
        "action", choices=["commit-salted", "verify-commit", "reveal-commit"]
    )
    parser.add_argument("file", type=Path)
    parser.add_argument("--seat")
    parser.add_argument("--content", type=Path)
    parser.add_argument("--receipt", type=Path)
    parser.add_argument("--uri")
    parser.add_argument("--prev", default=ZERO)
    parser.add_argument("--bits", type=int, default=16)
    parser.add_argument("--local-dry-run", action="store_true")
    args = parser.parse_args()
    if args.action == "verify-commit":
        if not args.local_dry_run or not args.content:
            parser.error("use --local-dry-run --content FILE")
        dryrun(json.loads(args.file.read_bytes()), args.content.read_bytes())
        print("OK")
    else:
        if not sys.stdin.isatty():
            parser.error("local terminal required")
        secret = getpass.getpass("Test seat secret (hex): ")
        if args.action == "commit-salted":
            content = args.file.read_bytes()
            record = prepare(content, args.seat, secret, args.prev, args.bits)
            print(
                save(record, content, Path.home() / ".tic-commit-vault"),
                file=sys.stderr,
            )
            print(json.dumps(record["request"]))
        else:

            def confirm(x):
                print(json.dumps(x, indent=2), file=sys.stderr)
                return all(
                    input(q + " [YES] ") == "YES"
                    for q in [
                        "专利新颖性已核清",
                        "双盲限制已解除",
                        "确认上述字段将不可逆公开",
                    ]
                )

            print(
                json.dumps(
                    reveal(
                        json.loads(args.file.read_bytes()),
                        json.loads(args.receipt.read_bytes()),
                        secret,
                        args.uri,
                        confirm,
                    )
                )
            )
