#!/usr/bin/env bash
# Proves the proof can fail: builds deliberately broken copies of the code against the
# unchanged rule, and checks that Rattle refuses every one. One harmless change must
# still pass, which shows the check can tell the two apart.
# Run inside the workshop, from this folder: ./check_proof_bites.sh
set -uo pipefail

here=$(cd "$(dirname "$0")" && pwd)
copy=/tmp/blackout-mutant
missed=0

# try NAME EXPECT FILE OLD NEW: copy the crate, replace OLD with NEW once in FILE, build.
try() {
  local name=$1 expect=$2 file=$3 old=$4 new=$5 got
  rm -rf "$copy" && cp -r "$here" "$copy" && rm -f "$copy"/bazel-*
  if ! grep -qF -- "$old" "$copy/$file"; then
    echo "SETUP ERROR  $name: text to replace not found"; missed=$((missed + 1)); return
  fi
  OLD=$old NEW=$new perl -0pi -e 's/\Q$ENV{OLD}\E/$ENV{NEW}/' "$copy/$file"
  if (cd "$copy" && bazel build //:blackout >/dev/null 2>&1); then got=passes; else got=refused; fi
  if [ "$got" = "$expect" ]; then echo "ok      $name: $got"; else echo "WRONG   $name: $got, expected $expect"; missed=$((missed + 1)); fi
}

try "hides everything" refused src/lib.rt "out.push(out_byte(mode, b));" "out.push(35);"
try "hides nothing" refused src/lib.rt "out.push(out_byte(mode, b));" "out.push(b);"
try "forgets the label token" refused src/lib.rt '|| same(w, b"token") ' ''
try "ignores letter case" refused src/lib.rt "word.push(lower(b));" "word.push(b);"
# A line feed (10) no longer ends a secret, so the secret runs on into the next line.
try "lets a secret run past a line break" refused src/lib.rt "is_blank(b) || b == 10 || b == 13" "is_blank(b) || b == 13"
try "control: a harmless rewording" passes src/lib.rt "b == 61 || b == 58" "b == 58 || b == 61"

rm -rf "$copy"
if [ "$missed" -gt 0 ]; then echo "$missed check(s) went wrong."; exit 1; fi
echo "Rattle refused every broken version and accepted the harmless one."
