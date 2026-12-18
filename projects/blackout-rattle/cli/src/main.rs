// Reads all of standard input, blacks out the secrets with the proved function,
// and writes the result. Written in Rattle's Rust dialect: proved safe, not proved correct.

use std::io;

fn main() {
    let mut input = Vec::new();
    let mut buffer = [0u8; 4096];
    loop {
        let count = match io::read(0, &mut buffer) {
            Ok(count) => count,
            Err(_) => return,
        };
        if count == 0 {
            break;
        }
        for i in 0..count {
            input.push(buffer[i]);
        }
    }
    let out = blackout::blackout(&input);
    let mut rest: &[u8] = &out;
    while rest.len() > 0 {
        match io::write(1, rest) {
            Ok(written) => rest = rest.split_at(written).1,
            Err(_) => return,
        }
    }
}
