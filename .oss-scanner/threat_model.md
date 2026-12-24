# Threat model: Rattle Payment Guard

## What the project is

A pure decision function `step` ([payment/src/lib.rt](../payment/src/lib.rt), compiled to Rust by
`compile.sh`) decides whether one payment request may debit a single-currency ledger. A small CLI
([guard.py](../guard.py)) stores the policy, requests, reviewer votes and ledger state in SQLite and
calls the compiled `build/payment` driver ([driver.rs](../driver.rs)) for every decision. Proof
tooling lives in [proof/](../proof) and [tests/](../tests). No real payments, no network, no credentials.

## In scope

- `payment/src/lib.rt`: the admission rules (positive amount, balance, spending allowance,
  per-payment ceiling, payee allow-list, two-reviewer quorum, third review at or above the
  threshold or when flagged, strictly increasing tickets, atomic rejection, conservation of
  balance + debits and allowance + debits).
- `guard.py`: binding of votes to a stored immutable request and to a reviewer slot, stale-vote
  rejection, payee resolution against the trusted list, argument marshalling to the driver,
  serialization of decisions with `BEGIN IMMEDIATE`, policy validation in `init`.
- `driver.rs`: parsing of the 13 u64 arguments.
- `compile.sh`: the contract-erasure step (a sed that must not change the executable semantics).
- `proof/` and `tests/mutations.py` insofar as a defect makes the verifier accept a broken rule
  (a false UNSAT or a mutation that is not detected).

## Adversarial inputs

- CLI arguments to `inspect`, `vote`, `decide`: ticket numbers and actor IDs chosen by an
  agent or a malicious reviewer (out-of-range, negative, zero, booleans when called as a library,
  2^64-1, tickets that were retired or never existed).
- Concurrent CLI invocations against the same database (races between votes and decisions,
  repeated `decide` of the same ticket).
- Ordering attacks: voting or deciding lower tickets after a higher one was accepted, replaying
  an accepted ticket, collecting votes before a request exists.
- Arguments to `step` itself: any u64 combination.

## Trusted (out of scope)

- The policy JSON passed to `init` and the SQLite file afterwards. Anyone who can write the
  database or the policy can set balances and reviewers directly.
- Identity: the caller supplies reviewer IDs; there is no authentication by design (README).
- The Rust compiler, Python, SQLite, Z3 and the Rattle/AnTT toolchain.
- Risk detection (`flagged`) and payee identity outside the numeric IDs.
- Local denial of service by the database owner (deleting files, holding the lock).

## Severity rubric

- **Critical**: a request is allowed (`event: allow`, nonzero debit) that violates a money rule:
  debit above balance, allowance or ceiling; an unlisted or zero payee; a replayed or lower ticket
  debits again; a debit that changes balance and allowance by different amounts or wraps u64.
- **High**: a dual-control bypass: allowed with fewer than two distinct reviewer slots, the same
  actor counted twice, a vote for one ticket counted for another, or a flagged / at-threshold
  request allowed without the third review. Also the verifier reporting UNSAT for a property the
  compiled code violates.
- **Medium**: a rejected request changes balance, allowance or the last ticket; a race that lets
  two concurrent decisions both commit; a stale vote accepted for a retired ticket without a debit.
- **Low**: crashes or unhandled exceptions on malformed CLI input with no state change; misleading
  `inspect` / `log` output; mutation suite missing a meaningful defect class.

## Useful proof-of-concept types

- A `unittest` case in `tests/test_payment.py` driving `init` + `handle` that ends with a debit
  the rules forbid, or a `status` that breaks `balance + spent == initial balance`.
- A concrete 13-value input line for `build/payment` (stdin) whose output violates a contract.
- A Z3 query or a mutation added to `tests/mutations.py` that the current proof fails to catch.
- A concurrency script spawning parallel `python3 guard.py decide N` processes.
