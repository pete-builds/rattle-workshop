"""Measures how fast four tools encode and decode a 10 MiB and a 100 MiB file of random bytes.
Run inside the workshop, from /work/speed, after setup-go.sh and
`(cd ../base64-rattle && bazel build //cli:cli)`:

    python3 run.py            # 5 runs of each, prints medians and writes run.json

The four tools, each run as a program that reads standard input and writes standard output:
- the Rattle cli, built with o3 = True (proved functions, unproved I/O loop around them),
- a Go program that uses Go's own encoding/base64 (go/main.go),
- the Python half of this demo (../base64-python/b64.py), plain Python,
- Python's own base64 module, which does the work in C.

Before any timing, every tool's output is checked to be identical, byte for byte.
"""

import hashlib
import json
import os
import pathlib
import random
import shutil
import statistics
import subprocess
import sys
import time

RUNS = int(os.environ.get("RUNS", "5"))
HERE = pathlib.Path(__file__).resolve().parent
WORK = pathlib.Path("/tmp/speed-run")
GO = "/toolchain/go1.27.5/go/bin/go"
SIZES = {"10 MiB": 10 * 2**20, "100 MiB": 100 * 2**20}

STDLIB_ENCODE = "import base64, sys; sys.stdout.buffer.write(base64.b64encode(sys.stdin.buffer.read()))"
STDLIB_DECODE = "import base64, sys; sys.stdout.buffer.write(base64.b64decode(sys.stdin.buffer.read(), validate=True))"


def tools():
    go_dir = WORK / "go"
    shutil.rmtree(go_dir, ignore_errors=True)
    shutil.copytree(HERE / "go", go_dir)
    env = dict(os.environ, GOTOOLCHAIN="local", GOPATH=str(WORK / "gopath"), GOCACHE=str(WORK / "gocache"),
               GOTELEMETRY="off")
    subprocess.run([GO, "build", "-o", "b64", "."], cwd=go_dir, env=env, check=True)
    rattle = HERE.parent / "base64-rattle" / "bazel-bin" / "cli" / "cli"
    python_half = HERE.parent / "base64-python" / "b64.py"
    return {
        "Rattle cli (O3)": lambda mode: [str(rattle), mode],
        "Go, encoding/base64": lambda mode: [str(go_dir / "b64"), mode],
        "Python half (plain Python)": lambda mode: [sys.executable, str(python_half), mode],
        "Python's base64 module (C)": lambda mode: [sys.executable, "-c", STDLIB_ENCODE if mode == "encode" else STDLIB_DECODE],
    }


def run(cmd, source, target):
    with open(source, "rb") as stdin, open(target, "wb") as stdout:
        start = time.perf_counter()
        subprocess.run(cmd, stdin=stdin, stdout=stdout, check=True)
        return time.perf_counter() - start


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    all_tools = tools()
    results = {}
    for size_name, size in SIZES.items():
        data = WORK / f"random-{size}"
        data.write_bytes(random.Random(size).randbytes(size))
        text = WORK / f"text-{size}"
        out = WORK / "out"
        # Every tool must give the same text, and the same bytes back, before anything is timed.
        run(all_tools["Python's base64 module (C)"]("encode"), data, text)
        want_text, want_data = digest(text), digest(data)
        for name, cmd in all_tools.items():
            run(cmd("encode"), data, out)
            assert digest(out) == want_text, f"{name} encodes {size_name} differently"
            run(cmd("decode"), text, out)
            assert digest(out) == want_data, f"{name} decodes {size_name} differently"
        print(f"{size_name}: all four tools give identical output, both ways")
        for name, cmd in all_tools.items():
            for mode, source in (("encode", data), ("decode", text)):
                times = [run(cmd(mode), source, out) for _ in range(RUNS)]
                results.setdefault(size_name, {}).setdefault(name, {})[mode] = times
                median = statistics.median(times)
                print(f"{size_name:8} {name:28} {mode}  median {median:8.3f} s  ({size / 2**20 / median:8.1f} MiB of original data per second)"
                      f"   runs " + " ".join(f"{t:.3f}" for t in times), flush=True)
    (HERE / "run.json").write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    main()
