"""Offline import guard for a staging COPY. No live endpoints."""

import sqlite3
from pathlib import Path
from contextlib import closing
from phase1_log import need, identity


def reserve(log, aliases, prior_seats):
    # Call only with the complete authoritative registration + prior ledger snapshot.
    with log.tx() as db:
        need(
            not db.execute("SELECT 1 FROM leaves LIMIT 1").fetchone(),
            409,
            "import_after_cutover",
        )
        for seat in set(aliases) | set(prior_seats):
            verdict = identity.classify_worker_id(seat)
            need(verdict["valid"] and seat == verdict["canonical"])
            actor = aliases.get(seat)
            db.execute(
                "INSERT INTO tic_public_aliases(seat_id,actor_uid,tier) VALUES (?,?,?)",
                (seat, actor, 1 if actor else 0),
            )


def legacy_receipt(copy, owner, digest):
    # owner supplied by authenticated application only; never return raw or unpublished material.
    with closing(
        sqlite3.connect(Path(copy).resolve().as_uri() + "?mode=ro", uri=True)
    ) as db:
        found = db.execute(
            "SELECT digest,stamp FROM idea_commit WHERE owner=? AND digest=?",
            (owner, digest),
        ).fetchone()
    need(found, 404, "unknown_commit")
    return dict(
        commit_mode="legacy_unsalted",
        digest=found[0],
        stamp=found[1],
        read_only=True,
        ranking_weight=0,
        badge=None,
    )
