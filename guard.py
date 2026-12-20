"""Offline simulation. Each file is a single-currency, single-period ledger."""

import argparse
from contextlib import closing, contextmanager
import json
import os
from pathlib import Path
import sqlite3
import subprocess

MAX = 2**64 - 1
SLOTS = ("first", "second", "operator")


def number(v, minimum=0):
    if type(v) is not int or not minimum <= v <= MAX:
        raise ValueError("invalid integer")
    return v


def init(path, policy):
    if set(policy) != {
        "balance",
        "allowance",
        "ceiling",
        "threshold",
        "currency",
        "payees",
        "approvers",
        "requests",
    }:
        raise ValueError("invalid policy keys")
    for k in ("balance", "allowance", "ceiling", "threshold"):
        number(policy[k])
    if (
        type(policy["currency"]) is not str
        or len(policy["currency"]) != 3
        or not policy["currency"].isascii()
        or not policy["currency"].isalpha()
        or not policy["currency"].isupper()
    ):
        raise ValueError("expected three uppercase currency letters")
    if not isinstance(policy["payees"], list):
        raise ValueError("expected payee list")
    for payee in policy["payees"]:
        number(payee, 1)
    approvers = policy["approvers"]
    if (
        set(approvers) != set(SLOTS)
        or len({number(approvers[k], 1) for k in SLOTS}) != 3
    ):
        raise ValueError("three distinct reviewers required")
    rows = []
    for req in policy["requests"]:
        if set(req) != {"ticket", "beneficiary", "amount", "flagged"}:
            raise ValueError("invalid request")
        for field in req:
            number(req[field], 0 if field == "flagged" else 1)
        rows.append((str(req["ticket"]), json.dumps(req)))
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("CREATE TABLE ledger(policy TEXT,state TEXT)")
        db.execute("CREATE TABLE requests(ticket TEXT PRIMARY KEY, payload TEXT)")
        db.execute(
            "CREATE TABLE votes(ticket TEXT,slot TEXT, PRIMARY KEY(ticket,slot))"
        )
        db.execute(
            "CREATE TABLE events(seq INTEGER PRIMARY KEY, ticket TEXT, detail TEXT)"
        )
        db.execute(
            "INSERT INTO ledger VALUES (?,?)",
            (
                json.dumps(policy),
                json.dumps([policy["balance"], policy["allowance"], 0]),
            ),
        )
        db.executemany("INSERT INTO requests VALUES (?,?)", rows)


@contextmanager
def locked(path):
    with (
        closing(
            sqlite3.connect(
                Path(path).resolve().as_uri() + "?mode=rw", uri=True, timeout=10
            )
        ) as db,
        db,
    ):
        db.execute("BEGIN IMMEDIATE")
        policy, state = map(json.loads, db.execute("SELECT * FROM ledger").fetchone())
        yield db, policy, state


def handle(path, action, ticket=0, actor=0):
    with locked(path) as (db, p, s):
        if action == "status":
            return dict(currency=p["currency"], balance=s[0], remaining=s[1], last=s[2])
        if action == "log":
            return [
                json.loads(row[0])
                for row in db.execute("SELECT detail FROM events ORDER BY seq")
            ]
        key = str(number(ticket, 1))
        row = db.execute(
            "SELECT payload FROM requests WHERE ticket=?", (key,)
        ).fetchone()
        if not row:
            raise ValueError("unknown request")
        req = json.loads(row[0])
        if req["ticket"] != ticket:
            raise ValueError("request mismatch")
        votes = {
            r[0] for r in db.execute("SELECT slot FROM votes WHERE ticket=?", (key,))
        }
        if action == "inspect":
            return dict(
                request=req,
                currency=p["currency"],
                votes=sorted(votes),
                review_required=bool(req["flagged"] or req["amount"] >= p["threshold"]),
            )
        if action == "vote":
            slot = next(
                (k for k, v in p["approvers"].items() if v == number(actor, 1)), None
            )
            if not slot or slot in votes or ticket <= s[2]:
                raise ValueError("unauthorized, duplicate or stale vote")
            db.execute("INSERT INTO votes VALUES (?,?)", (key, slot))
            out = dict(ticket=ticket, event="vote", slot=slot)
        elif action == "decide":
            payee = req["beneficiary"]
            listed = payee if payee in p["payees"] else 0
            values = [
                *s,
                ticket,
                payee,
                listed,
                req["amount"],
                p["ceiling"],
                p["threshold"],
                req["flagged"],
                *(ticket if slot in votes else 0 for slot in SLOTS),
            ]
            result = subprocess.check_output(
                [Path(__file__).resolve().parent / "build/payment"],
                input=" ".join(map(str, values)),
                text=True,
                timeout=5,
            )
            balance, remaining, last, debit, ok = map(int, result.split())
            out = dict(
                ticket=ticket,
                event="allow" if ok else "deny",
                debit=debit,
                balance=balance,
                remaining=remaining,
                last=last,
            )
            db.execute(
                "UPDATE ledger SET state=?", (json.dumps([balance, remaining, last]),)
            )
        else:
            raise ValueError("unknown operation")
        db.execute(
            "INSERT INTO events(ticket,detail) VALUES (?,?)", (key, json.dumps(out))
        )
        return out


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--db", default="local/demo.db")
    sub = cli.add_subparsers(dest="action", required=True)
    sub.add_parser("init").add_argument("file", type=Path)
    for name in ["inspect", "vote", "decide"]:
        parser = sub.add_parser(name)
        parser.add_argument("ticket", type=int)
        if name == "vote":
            parser.add_argument("actor", type=int)
    sub.add_parser("status")
    sub.add_parser("log")
    a = cli.parse_args()
    if a.action == "init":
        init(a.db, json.loads(a.file.read_text()))
    else:
        print(
            json.dumps(
                handle(a.db, a.action, getattr(a, "ticket", 0), getattr(a, "actor", 0))
            )
        )
