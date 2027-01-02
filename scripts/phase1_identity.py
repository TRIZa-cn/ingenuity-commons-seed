"""Site integration. Pass tic-pool binding.user and a private read-only identity DB.
No enrollment from caller fields. A site login by itself cannot prove seat ownership.
"""

import re
from phase1_log import identity


def site_actor(authenticate, registry):
    def resolve(auth):
        member = authenticate(auth)
        if not isinstance(member, str) or not re.fullmatch("[0-9a-f]{64}", member):
            raise PermissionError()
        with registry() as db:
            rows = db.execute(
                "select actor_uid from tic_actor_accounts where member_hash=? and active=1 limit 2",
                (member,),
            ).fetchall()
        if len(rows) != 1 or not identity.is_valid_actor_uid(rows[0][0]):
            raise PermissionError()
        return rows[0][0]

    return resolve


def review_eligible(record, current_tier):
    # Only verified scholars/curators with a still-valid credential can enter manual review.
    return (
        record["verification_status"] == "verified_commitment_and_metadata"
        and identity.is_valid_actor_uid(record["actor_uid"])
        and current_tier in identity.TRUST_TIERS[2:]
        and record["trust_tier_at_reveal"] in identity.TRUST_TIERS[2:]
    )
