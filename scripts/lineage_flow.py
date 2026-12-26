"""Local, target-specific shares. Use rational arithmetic until presentation."""
from collections import defaultdict
from fractions import Fraction
from graphlib import TopologicalSorter


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def fraction(value):
    return Fraction(str(value))


def allocate(weights, units=1000):
    """Largest remainder, stable tie-break by input order. 1 unit = 0.1% by default."""
    weights = list(map(fraction, weights))
    if not weights:
        return []
    total = sum(weights)
    require(total > 0 and min(weights) >= 0, "Invalid or all-zero incoming scores")
    quotas = [w * units / total for w in weights]
    result = [int(v) for v in quotas]
    rank = sorted(range(len(result)), key=lambda i: quotas[i] - result[i], reverse=True)
    for i in rank[:units - sum(result)]:
        result[i] += 1
    return result


def local_flow(node, parents, *, historical=False):
    """Return the input ledger, per-child ancestry and aggregate for one DAG.

    Each sibling edge has one vote. An external edge gets one vote in the
    reflexive graph. For historical graphs the external group has one vote,
    split by archived parent score times port fraction. No fitted parameters.
    """
    subs = node["subnodes"]
    ids = [s["id"] for s in subs]
    require(ids and len(set(ids)) == len(ids), "Duplicate or empty child list")
    pred = {k: [] for k in ids}
    for a, b in node["internal_edges"]:
        require(a in pred and b in pred and a not in pred[b], f"Invalid edge {a}->{b}")
        pred[b].append(a)
    order = list(TopologicalSorter(pred).static_order())
    ext = defaultdict(list)
    for i, edge in enumerate(parents):
        ports = edge["target_ports"]
        require(len({p["sub"] for p in ports}) == len(ports) and
                sum(fraction(p["w"]) for p in ports) == 1, "Invalid target ports")
        for port in ports:
            require(port["sub"] in pred and fraction(port["w"]) > 0, "Invalid target port")
            score = fraction(edge["macro_shapley"]["phi"]) if historical else 1
            require(score >= 0, "Negative prior")
            ext[port["sub"]].append((i, edge["from"], score * fraction(port["w"])))
    raw = [s.get("sub_weight") for s in subs]
    if historical and all(x is None for x in raw):
        raw = [Fraction(1, len(ids)) for _ in ids]
    weights = dict(zip(ids, map(fraction, raw)))
    require(sum(weights.values()) == 1 and min(weights.values()) > 0, "Invalid child weights")
    ledger, flow, total = {}, {}, defaultdict(Fraction)
    for k in order:
        incoming = [("internal", p, None, 1) for p in pred[k]]
        denom = sum(x[2] for x in ext[k]) if historical else 1
        if ext[k]:
            require(denom > 0, "Missing port weight")
            incoming += [("external", p, i, w / denom) for i, p, w in ext[k]]
        ledger[k] = []
        flow[k] = defaultdict(Fraction)
        if not incoming:
            # Never give a prior credit for a historically unconnected source.
            require(historical or not parents, f"Unanchored child {k}")
            flow[k]["local"] = 1
        votes = [x[3] for x in incoming]
        for (kind, source, i, vote), units in zip(incoming, allocate(votes)):
            w = fraction(vote) / sum(votes)
            entry = {"kind": kind, "from": source, "weight": str(w), "share_pct": units / 10}
            if kind == "external":
                entry["edge_index"] = i
                flow[k][i] += w
            else:
                for ancestor, amount in flow[source].items():
                    flow[k][ancestor] += w * amount
            ledger[k].append(entry)
        require(sum(flow[k].values()) == 1, f"Ancestry leak {k}")
        for ancestor, amount in flow[k].items():
            total[ancestor] += weights[k] * amount
    require(sum(total.values()) == 1, "Macro conservation failure")
    return ledger, flow, total


def aggregate(node, parents, check=False):
    ledger, flow, total = local_flow(node, parents)
    ancestry = {k: {parents[i]["from"] if i != "local" else "local": str(w)
                    for i, w in row.items()} for k, row in flow.items()}
    require(len({e["from"] for e in parents}) == len(parents), "Duplicate macro parent")
    if parents:
        require("local" not in total and set(total) == set(range(len(parents))), "Missing parent")
    if check:
        require(node["subnode_inputs"] == ledger and node["ancestry"] == ancestry,
                f"Invalid local weights or propagation for {node['id']}")
    else:
        node.update(subnode_inputs=ledger, ancestry=ancestry)
    for i, units in enumerate(allocate(total[j] for j in range(len(parents)))):
        edge = parents[i]
        w = total[i]
        derived = dict(share_pct=units / 10, fraction=str(w), phi=float(w))
        if check:
            require(all(edge[key] == value for key, value in derived.items()), "Macro flow mismatch")
        else:
            edge.update(derived)


def date_window(text):
    """Bound archived publication dates conservatively, including coarse ranges."""
    import calendar
    import re
    from datetime import date

    if text.startswith("pre-"):
        return date.min, date(int(text[4:]) - 1, 12, 31)
    if "–" in text or "/" in text:
        a, b = re.split("[–/]", text)
        b = b.strip()
        return date(int(a), 1, 1), date(int(a[:2] + b if len(b) == 2 else b), 12, 31)
    if re.fullmatch(r"\d{4}", text):
        return date(int(text), 1, 1), date(int(text), 12, 31)
    if re.fullmatch(r"\d{4}-\d\d", text):
        year, month = map(int, text.split("-"))
    elif re.fullmatch(r"\d{4}-\d\d-\d\d", text):
        return (date.fromisoformat(text),) * 2
    else:
        *day, name, year = text.split()
        year = int(year)
        month = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split().index(name) + 1
        if day:
            return (date(year, month, int(day[0])),) * 2
    return date(year, month, 1), date(year, month, calendar.monthrange(year, month)[1])


def historical_view(raw):
    """Derive a display layer without changing archived observations or priors."""
    times = {n["id"]: date_window(n["date"]) for n in raw["nodes"]}
    require(len(times) == len(raw["nodes"]), "Repeated historical node")
    incoming = {k: [] for k in times}
    excluded, edges, details = [], [], {}
    for e in raw["edges"]:
        src, dst = e["from"], e["to"]
        prior = fraction(e["macro_shapley"]["phi"])
        require(prior >= 0, "Negative archived prior")
        if times[src][0] > times[dst][1] or not prior:
            excluded.append(dict(source=src, target=dst, reason="date" if prior else "zero-prior"))
            continue
        incoming[dst].append(e)
    list(TopologicalSorter({k: {e["from"] for e in v} for k, v in incoming.items()}).static_order())
    for n in raw["nodes"]:
        key = n["id"]
        parents = incoming[key]
        detail = details[key] = {}
        if n.get("subnodes"):
            ledger, _, total = local_flow(n, parents, historical=True)
            detail["inputs"] = ledger
            detail["child_weights"] = {s["id"]: str(fraction(s.get("sub_weight", Fraction(1, len(ledger)))))
                                        for s in n["subnodes"]}
        else:
            total = {i: fraction(e["macro_shapley"]["phi"]) for i, e in enumerate(parents)}
        if not parents:
            continue
        scores = [total[i] for i in range(len(parents))]
        if total.get("local"):
            scores.append(total["local"])
        units = allocate(scores)
        if total.get("local"):
            detail["local_pct"] = units[-1] / 10
        for i, e in enumerate(parents):
            src = e["from"]
            edges.append(dict(source=src, target=key, relation=e.get("type", "lineage"),
                              prior=e["macro_shapley"]["phi"], contrib_share_pct=units[i] / 10,
                              fraction=str(scores[i] / sum(scores)), date_overlap=times[src][1] > times[key][0]))
    return details, edges, excluded
