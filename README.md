# Rattle Payment Guard

[![AnTT](https://github.com/asdat/rattle-payment-guard/actions/workflows/native.yml/badge.svg)](https://github.com/asdat/rattle-payment-guard/actions/workflows/native.yml)
[![Symbolic checks](https://github.com/asdat/rattle-payment-guard/actions/workflows/check.yml/badge.svg)](https://github.com/asdat/rattle-payment-guard/actions/workflows/check.yml)

A local simulator for agent payment decisions. Request 1 in the demo asks for €100.00. Two reviewers voted for it and the beneficiary is listed. It still needs an independent review because the amount equals the review threshold. A retry of an accepted ticket can never debit this ledger again under the stated assumptions.

**No real money moves.** This project has no account credentials, payment provider or bank connection.

## Run the example

Use Rust 1.92.0 and Python 3.12 from the repository root. Start in an empty directory for ledger data or choose another database using `--db FILE` before each subcommand.

```sh
./compile.sh
python3 guard.py init demo.json
python3 guard.py inspect 1
python3 guard.py vote 1 101
python3 guard.py vote 1 102
python3 guard.py decide 1
python3 guard.py vote 1 103
python3 guard.py decide 1
python3 guard.py decide 1
python3 guard.py status
python3 guard.py log
```

The decisions debit 0, 10000 and 0 minor units. The final balance is 40000 with 10000 left in the spending allowance. The database is local/demo.db. Initialization refuses to overwrite an existing ledger.

## Rules and assumptions

- Use a single currency and spending period per database. Balances, amounts and limits use unsigned integer minor units. No floating point, currency conversion, rollover or refunds.
- A trusted host assigns each immutable request a unique positive ticket. Higher accepted tickets retire all lower ones, including those skipped. Rejections preserve the position and both balances. The event log still records them.
- Two distinct designated reviewer slots must attest to the ticket. A third reviewer must also attest if any risk flag is set or the amount reaches the threshold. This extra vote cannot override a spending limit or unlisted beneficiary.
- The CLI selects the matching payee from a trusted list, binds votes to a stored request and serializes decisions using SQLite. The caller supplies simulated identities. There is no identity verification. Keep the database and inputs under trusted control. Never treat a CLI vote as evidence of actual human consent.

## Verification

[AnTT](.github/workflows/native.yml) builds the original [total Rattle function](payment/src/lib.rt) with twelve postconditions. [Z3](proof/verify.py) checks all u64 arguments using the source interpreter and checked Rust MIR, including exact admission, arithmetic safety, atomic rejection and the preservation of balances plus accumulated debits. Starting with zero spending, each committed step preserves both conservation equations. The last accepted ticket never decreases.

The [mutation suite](tests/mutations.py) requires a concrete witness for each of fifteen deliberately broken rules. Five host tests cover a race of twelve concurrent requests, stale approvals, a wrong payee, flagged requests and the maximum u64 amount.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
pip install z3-solver==4.15.4.0
./check.sh
```

[Expected proof output](VERIFICATION.txt) · [CI artifacts](https://github.com/asdat/rattle-payment-guard/actions/workflows/check.yml)

The proof covers only the pure decision function. It assumes correct immutable inputs and serialized state. SQLite, the Python adapter, vote authentication, risk detection, actual payments and external effects are outside the proof. The executable uses the contract-erased Rust subset.

[Agent Firewall](https://github.com/asdat/rattle-agent-runtime) · [All projects](https://github.com/asdat/awesome-rattle) · [Apache 2.0](LICENSE)
