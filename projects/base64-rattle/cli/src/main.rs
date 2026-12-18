// `cli encode` or `cli decode`: reads all of standard input, runs the proved function, and
// writes the result. Invalid text for `decode` prints "invalid" to standard error and exits
// with 1. Written in Rattle's Rust dialect: proved safe, not proved correct.

use std::env;
use std::io;
use std::process;

fn same(a: &[u8], b: &[u8]) -> bool {
    if a.len() != b.len() {
        return false;
    }
    for i in 0..a.len() {
        if a[i] != b[i] {
            return false;
        }
    }
    true
}

fn write_all(file: u32, bytes: &[u8]) {
    let mut rest: &[u8] = bytes;
    while rest.len() > 0 {
        match io::write(file, rest) {
            Ok(written) => rest = rest.split_at(written).1,
            Err(_) => process::exit(3),
        }
    }
}

fn main() {
    let mut args = env::args();
    let _program = args.next_bytes();
    let encoding = match args.next_bytes() {
        Some(mode) if same(mode, b"encode") => true,
        Some(mode) if same(mode, b"decode") => false,
        _ => {
            write_all(2, b"usage: cli encode|decode < input > output\n");
            process::exit(2)
        }
    };
    let mut input = Vec::new();
    let mut buffer = [0u8; 65536];
    loop {
        let count = match io::read(0, &mut buffer) {
            Ok(count) => count,
            Err(_) => process::exit(3),
        };
        if count == 0 {
            break;
        }
        for i in 0..count {
            input.push(buffer[i]);
        }
    }
    if encoding {
        write_all(1, &base64::encode(&input));
        return;
    }
    match base64::decode(&input) {
        Some(out) => write_all(1, &out),
        None => {
            write_all(2, b"invalid\n");
            process::exit(1)
        }
    }
}
