include!("build/payment.rs");
fn main() {
    use std::io::Read;
    let mut line = String::new();
    std::io::stdin().read_to_string(&mut line).unwrap();
    let v: Vec<u64> = line
        .split_whitespace()
        .map(|x| x.parse().unwrap())
        .collect();
    assert_eq!(v.len(), 13);
    let (b, r, t, d, a) = step(
        v[0], v[1], v[2], v[3], v[4], v[5], v[6], v[7], v[8], v[9], v[10], v[11], v[12],
    );
    println!("{b} {r} {t} {d} {a}");
}
