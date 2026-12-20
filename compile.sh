#!/bin/sh
set -eu
mkdir -p build
sed '/^#\[total\]$/d; /^    ensures .*}$/d' payment/src/lib.rt > build/payment.rs
rustc --edition 2024 --crate-type lib -C overflow-checks=yes --emit mir build/payment.rs -o build/payment.mir
test -f driver.rs || exit 0
rustc --edition 2024 -C overflow-checks=yes driver.rs -o build/payment
