"""Independent payment policy, including conservation over committed histories."""

from pathlib import Path
import z3 as z
from mir import MAX, interpret
from source import evaluate

args = z.Ints(
    "balance remaining last ticket beneficiary listed amount ceiling threshold flagged vote_a vote_b review"
)
(
    balance,
    remaining,
    last,
    ticket,
    beneficiary,
    listed,
    amount,
    ceiling,
    threshold,
    flagged,
    vote_a,
    vote_b,
    review,
) = args
domain = z.And(*[z.And(x >= 0, x <= MAX) for x in args])


def same(xs, ys):
    return z.And(*[x == y for x, y in zip(xs, ys, strict=True)])


need = z.Or(flagged != 0, amount >= threshold)
valid = z.And(
    ticket >= last + 1,
    listed > 0,
    beneficiary == listed,
    amount >= 1,
    balance >= amount,
    remaining >= amount,
    ceiling >= amount,
    ticket == vote_a,
    ticket == vote_b,
    z.Implies(need, review == ticket),
)
prior, spent, funds, cap = z.Ints("prior spent funds cap")


def properties(out):
    money, limit, high, debit, ok = out
    history = z.And(spent >= 0, balance + spent == funds, remaining + spent == cap)
    updated = spent + z.If(valid, amount, 0)
    return {
        "admission": (ok == 1) == valid,
        "exact": z.Implies(
            valid, same(out, (balance - amount, remaining - amount, ticket, amount, 1))
        ),
        "atomic": z.Implies(z.Not(valid), same(out, (balance, remaining, last, 0, 0))),
        "limits": z.And(debit <= ceiling, debit <= balance, debit <= remaining),
        "positive": z.Implies(ok == 1, debit > 0),
        "whitelist": z.Implies(ok == 1, z.And(listed > 0, beneficiary == listed)),
        "dual_control": z.Implies(ok == 1, z.And(vote_a == ticket, vote_b == ticket)),
        "escalation": z.Implies(z.And(ok == 1, need), review == ticket),
        "freshness": z.Implies(ok == 1, z.And(high == ticket, ticket > last)),
        "no_replay": z.Implies(
            prior <= last, z.And(high >= prior, z.Implies(ticket <= prior, ok == 0))
        ),
        "conservation": z.And(money + debit == balance, limit + debit == remaining),
        "history_step": z.Implies(
            history,
            z.And(
                updated <= funds,
                updated <= cap,
                money + updated == funds,
                limit + updated == cap,
            ),
        ),
    }


def obligations():
    direct, unsafe = evaluate(Path("payment/src/lib.rt").read_text(), args, 5)
    paths, risk = interpret("payment", args, 5)
    cases = {"source_contracts": [unsafe], "missing_return_or_overflow": [risk]}
    groups = {}
    for path, output in paths:
        groups.setdefault(output, []).append(path)
    for output, conditions in groups.items():
        path = z.Or(*conditions)
        claims = properties(output)
        claims["source_equals_mir"] = same(output, direct)
        for key, claim in claims.items():
            cases.setdefault(key, []).append(z.And(path, z.Not(claim)))
    return {key: z.And(domain, z.Or(*bad)) for key, bad in cases.items()}


if __name__ == "__main__":
    for name, formula in obligations().items():
        solver = z.Solver()
        solver.set(timeout=30000)
        solver.add(formula)
        Path("build", name + ".smt2").write_text(solver.to_smt2())
        answer = solver.check()
        if answer != z.unsat:
            raise SystemExit(
                f"{name}: {solver.model() if answer == z.sat else solver.reason_unknown()}"
            )
        print(name, "UNSAT")
