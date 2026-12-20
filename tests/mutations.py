"""Require a concrete witness for each deliberate bug in a temporary copy."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import z3

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'proof'))
from verify import obligations

source = (root / 'payment/src/lib.rt').read_text()
header, body = source.split('\n{\n')
bugs = [
 ('no_replay','ticket <= last','ticket < last'),
 ('whitelist','beneficiary == 0 || ',''),
 ('whitelist',' || beneficiary != listed',''),
 ('positive','amount == 0 || ',''),
 ('missing_return_or_overflow','amount > balance || ',''),
 ('missing_return_or_overflow','amount > remaining || ',''),
 ('limits',' || amount > ceiling',''),
 ('dual_control','vote_a != ticket || ',''),
 ('dual_control',' || vote_b != ticket',''),
 ('escalation','amount < threshold','amount <= threshold'),
 ('escalation','flagged == 0 && ',''),
 ('escalation','review == ticket','review > 0'),
 ('history_step','balance - amount,','balance,'),
 ('freshness','ticket, amount, 1','last, amount, 1'),
 ('atomic','remaining, last, 0','remaining, ticket, 0'),
]
with tempfile.TemporaryDirectory() as work:
    os.chdir(work)
    Path('payment/src').mkdir(parents=True)
    for prop, old, new in bugs:
        if body.count(old) != 1:
            raise RuntimeError(old)
        Path('payment/src/lib.rt').write_text(header + "\n{\n" + body.replace(old, new, 1))
        subprocess.run([root / 'compile.sh'], check=True)
        s = z3.Solver()
        s.add(obligations()[prop])
        if s.check() != z3.sat:
            raise RuntimeError(f'No counterexample for {prop} after changing {old}')
        print('Detected', prop, old.strip(), '=>', new.strip() or '[removed]')
    os.chdir(root)
