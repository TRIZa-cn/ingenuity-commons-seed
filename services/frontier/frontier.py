"""Short, exclusive, opt-in leases for published OpenAlex start works."""
import json
import re
from collections import Counter
from pathlib import Path

TTL = 1800
LIMIT = 2
MAX_CANDIDATES = 96


def load(snapshot):
    degree = Counter(e['target'] for e in snapshot['edges'])
    return {n['id'] for n in snapshot['nodes']
            if re.fullmatch(r'OA_W[0-9]{1,18}', n['id']) and degree[n['id']] < 2}


def initialize(db):
    db.execute('CREATE TABLE IF NOT EXISTS seed_lease(work TEXT PRIMARY KEY, owner TEXT, expires INTEGER)')
    db.execute('''CREATE TABLE IF NOT EXISTS seed_daily(
        day TEXT PRIMARY KEY, rounds INTEGER, planned INTEGER, collided INTEGER,
        reassigned INTEGER, granted INTEGER, retries INTEGER, empty INTEGER)''')
    db.execute('CREATE INDEX IF NOT EXISTS seed_owner ON seed_lease(owner, expires)')


def reserve(db, owner, body, now, eligible):
    # Caller holds BEGIN IMMEDIATE across inspection, allocation and commit.
    if not isinstance(body, dict) or set(body) != {'candidates'}:
        raise ValueError()
    keys = body['candidates']
    if not isinstance(keys, list) or not 1 <= len(keys) <= MAX_CANDIDATES:
        raise ValueError()
    if any(not isinstance(k,str) or not re.fullmatch(r'OA_W[0-9]{1,18}', k) for k in keys):
        raise ValueError()
    db.execute('DELETE FROM seed_lease WHERE expires<=?', (now,))
    active = db.execute('SELECT work,expires FROM seed_lease WHERE owner=? ORDER BY rowid', (owner,)).fetchall()
    # Count only fresh allocations. Keep no list of seats or candidates in metrics.
    day = (now + 8*3600)//86400
    db.execute('INSERT OR IGNORE INTO seed_daily VALUES(?,0,0,0,0,0,0,0)', (day,))
    if active:
        db.execute('UPDATE seed_daily SET retries=retries+1 WHERE day=?', (day,))
        return dict(works=[w for w,_ in active if w in keys and w in eligible], expires=active[0][1])
    ordered = [work for work in dict.fromkeys(keys) if work in eligible]
    planned = ordered[:LIMIT]
    selected = []
    for work in ordered:
        if db.execute('INSERT OR IGNORE INTO seed_lease VALUES(?,?,?)', (work,owner,now+TTL)).rowcount:
            selected.append(work)
        if len(selected) == LIMIT:
            break
    # Compare the eligible prefix with the actual allocation. A full pool
    # can suppress a collision without providing a replacement.
    collisions = len(set(planned).difference(selected))
    replacements = len(set(selected).difference(planned))
    db.execute("""UPDATE seed_daily SET rounds=rounds+1, planned=planned+?,
        collided=collided+?, reassigned=reassigned+?, granted=granted+?,
        empty=empty+? WHERE day=?""",
        (len(planned),collisions,replacements,len(selected),int(not selected),day))
    return dict(works=selected, expires=now+TTL)
