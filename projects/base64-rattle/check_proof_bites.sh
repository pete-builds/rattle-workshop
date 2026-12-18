#!/usr/bin/env bash
# Proves the proof can fail: builds deliberately broken copies of the code against the
# unchanged rule, and checks that Rattle refuses every one. One harmless change must still
# pass, which shows the check can tell the two apart.
#
# Each broken copy is also built WITHOUT proofs and run on one input, beside the real,
# proved program. That shows the copy is real code that compiles (so the refusal is the
# proof's doing, not a typo), and that its output breaks the rule, so no proof of it could
# exist. Some refusals are an open goal; others are the hand-written proof no longer
# fitting the changed code. Either way, the copy's output shows the contract is false for it.
#
# Run inside the workshop, from this folder, after `bazel build //cli:cli`: ./check_proof_bites.sh
set -uo pipefail

here=$(cd "$(dirname "$0")" && pwd)
copy=/tmp/base64-mutant
lib=$here/bazel-bin/external/rattle+/library
wrong=0

if [ ! -f "$lib/std/std.rti" ] || [ ! -x "$here/bazel-bin/cli/cli" ]; then echo "Run 'bazel build //cli:cli' first."; exit 2; fi

# Builds the copy's cli without proofs, runs it as `cli MODE` on INPUT, and prints what it
# wrote. Returns 1 if the copy does not even compile.
show() {
  local mode=$1 input=$2 libs=() c
  for c in core os access heap global alloc std; do libs+=("$c=$lib/$c/$c.rti"); done
  if ! (cd "$copy" && /toolchain/src/rattle/rattle/build/rattle build --unproved --crate-name cli --output /tmp/mutant-cli \
    --library-crates core,os,access,heap,global,alloc,std "${libs[@]}" \
    base64=src/lib.rt,core,std cli=cli/src/main.rs,base64,core,std >/dev/null 2>&1); then
    echo "(does not compile)"; return 1
  fi
  printf '%b' "$input" | /tmp/mutant-cli "$mode" 2>&1 | python3 -c 'import sys; print(repr(sys.stdin.buffer.read())[1:])'
}

# try NAME EXPECT MODE INPUT OLD NEW: copy the crate, replace OLD with NEW once in src/lib.rt, build.
try() {
  local name=$1 expect=$2 mode=$3 input=$4 old=$5 new=$6 got="" log runs rule
  rm -rf "$copy" && cp -r "$here" "$copy" && rm -f "$copy"/bazel-*
  if ! grep -qF -- "$old" "$copy/src/lib.rt"; then
    echo "SETUP ERROR  $name: text to replace not found"; wrong=$((wrong + 1)); return
  fi
  OLD=$old NEW=$new perl -0pi -e 's/\Q$ENV{OLD}\E/$ENV{NEW}/' "$copy/src/lib.rt"
  if runs=$(show "$mode" "$input"); then :; else got=" (and does not compile)"; fi
  rule=$(printf '%b' "$input" | "$here/bazel-bin/cli/cli" "$mode" 2>&1 | python3 -c 'import sys; print(repr(sys.stdin.buffer.read())[1:])')
  # A broken copy must break the rule on its input; the harmless change must not.
  if [ "$expect" = refused ] && [ "$runs" = "$rule" ]; then got="${got:-} (but it gives the right answer)"; fi
  if [ "$expect" = passes ] && [ "$runs" != "$rule" ]; then got="${got:-} (but it gives a wrong answer)"; fi
  if log=$(cd "$copy" && bazel build //:base64 2>&1); then got="passes$got"; else got="refused$got"; fi
  if [ "$got" = "$expect" ]; then echo "ok      $name: $got"; else echo "WRONG   $name: $got, expected $expect"; wrong=$((wrong + 1)); fi
  printf '        cli %s on "%s": broken copy writes %s, the proved program writes %s\n' "$mode" "$input" "$runs" "$rule"
  if [ "$got" = refused ]; then
    grep -m1 -E "^error" <<<"$log" | python3 -c 'import sys; print("        Rattle says: " + sys.stdin.read().strip()[:100])'
  fi
}

try "the encoder copies its input unchanged" refused encode 'foobar' \
  "    let mut out = Vec::new();
    let mut i = 0;
    'groups: while data.len() - i >= 3 {" \
  "    let mut out = Vec::new();
    for &b in data {
        out.push(b);
    }
    if out.len() <= data.len() {
        return out;
    }
    let mut i = 0;
    'groups: while data.len() - i >= 3 {"
try "the encoder writes - in place of +" refused encode '\xf8' \
  "        b'+'
    } else {
        b'/'" \
  "        b'-'
    } else {
        b'/'"
try "the encoder forgets the padding" refused encode 'f' \
  "        out.push(b'=');
        out.push(b'=');
" ""
try "the encoder swaps the middle two letters" refused encode 'foo' \
  "        out.push(letter(a % 4 * 16 + b / 16));
        out.push(letter(b % 16 * 4 + c / 64));" \
  "        out.push(letter(b % 16 * 4 + c / 64));
        out.push(letter(a % 4 * 16 + b / 16));"
try "the decoder accepts non-zero fill bits" refused decode 'Zh==' \
  "                if b % 16 != 0 {
                    return None;
                }
" ""
try "the decoder accepts padding in the middle" refused decode 'Zg==Zm9v' \
  "if text.len() - i == 4 && z == b'='" "if z == b'='"
try "the decoder accepts - as +" refused decode '-A==' \
  "} else if c == b'+' {" "} else if c == b'+' || c == b'-' {"
try "control: a harmless rewording" passes decode 'Zm9v' \
  "if b'A' <= c && c <= b'Z' {" "if c <= b'Z' && b'A' <= c {"

rm -rf "$copy" /tmp/mutant-cli
if [ "$wrong" -gt 0 ]; then echo "$wrong check(s) went wrong."; exit 1; fi
echo "Rattle refused every broken version, each of which compiles and runs without proofs, and accepted the harmless one."
