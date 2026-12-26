"""Transfer exactly one .manifest.json / .jsonl pair, without executing worker code."""
from pathlib import Path
import argparse
import hashlib
import json
import re
import tempfile
import zipfile

if __package__:
    from .ecs_merge_coordinator import INBOX_ROOT, read_batch, slugify
else:
    from ecs_merge_coordinator import INBOX_ROOT, read_batch, slugify


def pack(manifest, output):
    info, _, _ = read_batch(manifest)
    batch = manifest.with_name(info["batch_file"])
    with zipfile.ZipFile(output, "x", zipfile.ZIP_DEFLATED) as archive:
        for path in (manifest,batch):
            archive.write(path,path.name)
    return hashlib.sha256(output.read_bytes()).hexdigest()


def receive(archive, expected, inbox=INBOX_ROOT, *, expected_worker=None):
    if archive.stat().st_size > 5_000_000 or hashlib.sha256(archive.read_bytes()).hexdigest()!=expected:
        raise ValueError("Wrong archive size or digest")
    with zipfile.ZipFile(archive) as bundle, tempfile.TemporaryDirectory() as tmp:
        files=bundle.infolist()
        if len(files)!=2 or sum(f.file_size for f in files)>4_065_536:
            raise ValueError("Unexpected package contents")
        for f in files:
            if not re.fullmatch(r"[a-zA-Z0-9_-]+[.](jsonl|manifest[.]json)",f.filename):
                raise ValueError("Unexpected file")
        manifest=next(f for f in files if f.filename.endswith(".manifest.json"))
        if manifest.file_size>65536:
            raise ValueError("Oversized manifest")
        declared=json.loads(bundle.read(manifest))["worker_id"]
        if expected_worker is not None and declared!=expected_worker:
            raise ValueError("sender does not match assigned worker")
        worker=slugify(declared)
        if not re.fullmatch(r"[a-z0-9_]{1,48}",worker):
            raise ValueError("Invalid worker name")
        stage=Path(tmp)/worker
        stage.mkdir()
        for f in files:
            with (stage/f.filename).open("xb") as stream:
                stream.write(bundle.read(f))
        read_batch(stage/manifest.filename)
        target=inbox/worker
        if inbox.is_symlink() or target.is_symlink():
            raise ValueError("Unexpected inbox link")
        target.mkdir(parents=True,exist_ok=True)
        for f in sorted(files,key=lambda f:f is manifest):
            dest=target/f.filename
            data=(stage/f.filename).read_bytes()
            if dest.is_symlink() or (dest.exists() and dest.read_bytes()!=data):
                raise ValueError("Conflicting batch")
            if not dest.exists():
                with dest.open("xb") as out:
                    out.write(data)
        return target/manifest.filename


if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("archive",type=Path)
    parser.add_argument("sha256",help="Digest supplied separately by the submitting seat")
    parser.add_argument("--expected-worker",required=True,
                        help="Use the externally verified assignment, never a value copied from the manifest")
    args=parser.parse_args()
    try:
        print(receive(args.archive,args.sha256.lower(),expected_worker=args.expected_worker))
    except (ValueError,KeyError,TypeError,OSError,zipfile.BadZipFile,StopIteration) as error:
        parser.error(f"Rejected archive: {error}")
