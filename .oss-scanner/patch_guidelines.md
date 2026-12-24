# Patch guidelines

- Keep fixes narrow. Change only what the finding needs; do not refactor or rename.
- Do not change public CLI behaviour or the `step` signature unless the fix requires it.
- If you change `payment/src/lib.rt`, keep every `ensures` clause provable and update
  `VERIFICATION.txt` only when the set of checked properties really changes.
- Add a regression test: a case in `tests/test_payment.py` for host bugs, or a mutation in
  `tests/mutations.py` / an obligation in `proof/verify.py` for decision-function bugs.
- Run the full check (Rust 1.92.0, Python 3.12, z3-solver 4.15.4.0):

  ```sh
  mkdir -p build && ./check.sh > build/results.txt && diff -u VERIFICATION.txt build/results.txt
  ```

  or offline in Docker: `docker run --rm --network none oss-rattle-payment-guard`.
- Python follows the existing Black-compatible style (`black guard.py tests/`); Rust drivers
  follow `rustfmt`.
