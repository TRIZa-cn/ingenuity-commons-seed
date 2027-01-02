"""Import an operator-verified snapshot into an empty, isolated ledger only."""

import re
from phase1_log import identity, need


def import_registry(log, historical, registrations):
    # Reject partial initialization. Never infer ownership from an alias alone.
    reserved = set(historical)
    need(reserved, 409, "history_required")
    with log.tx() as db:
        need(
            not db.execute(
                "select 1 from leaves union all select 1 from tic_public_aliases limit 1"
            ).fetchone(),
            409,
            "already_initialized",
        )
        db.execute(
            "create table tic_actor_accounts(member_hash text primary key,actor_uid text unique not null,active integer not null check(active in (0,1)))"
        )
        seats = {}
        for row in registrations:
            actor = row["actor_uid"]
            need(
                identity.is_valid_actor_uid(actor)
                and re.fullmatch("[0-9a-f]{64}", row["member_hash"])
            )
            db.execute(
                "insert into tic_actor_accounts values(?,?,1)",
                (row["member_hash"], actor),
            )
            for seat in row["seats"]:
                need(seat not in seats, 409, "ambiguous_owner")
                seats[seat] = actor
        for seat in reserved.union(seats):
            verdict = identity.classify_worker_id(seat)
            need(verdict["valid"] and seat == verdict["canonical"])
            db.execute(
                "insert into tic_public_aliases(seat_id,actor_uid,tier) values(?,?,?)",
                (seat, seats.get(seat), int(seat in seats)),
            )
    return {"reserved": len(reserved.union(seats)), "linked": len(seats)}
