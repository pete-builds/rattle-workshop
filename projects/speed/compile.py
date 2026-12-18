"""Measures the time from a one-line edit to a working binary, for three ways of building a
Base64 program. Run inside the workshop, from /work/speed, after setup-go.sh:

    python3 compile.py            # 5 runs of each, prints medians and writes compile.json

The three ways:
- Rattle with proofs: `bazel build //cli:cli` in a copy of ../base64-rattle. Every build
  checks every proof it touches. The copy builds a debug binary (o3 = True removed), since
  Rattle's speed aim is about debug builds.
- Rattle without proofs: `rattle build --unproved`, and `--incremental` for edits, as
  Rattle's README describes. Rattle's standard library is taken already built by Bazel.
  The incremental session rebuilds when it reads a line on its input. The time runs from
  sending that line to the session's "ok". Before each request, the script checks that the
  binary has not changed since the edit, so no rebuild happened early.
- Go: `go build` of go/main.go, which uses Go's own encoding/base64.

The edit is the same kind for all three: the text of the usage line in the program's main
file, with a new number each time, so no cache has seen it before. After each build the new
binary is run, and must print the new usage line: a build that does not work does not count.

For Rattle there is a second kind of edit, inside the proved library (src/lib.rt): a new
one-line function, with a new number each time. Its proofs, and the library's, are checked
again. After such a build the binary must still encode "foobar" as "Zm9vYmFy".
"""

import json
import os
import pathlib
import re
import shutil
import statistics
import subprocess
import sys
import time

RUNS = int(os.environ.get("RUNS", "5"))
HERE = pathlib.Path(__file__).resolve().parent
RATTLE_SRC = HERE.parent / "base64-rattle"
RATTLE = "/toolchain/src/rattle/rattle/build/rattle"
GO = "/toolchain/go1.27.5/go/bin/go"
WORK = pathlib.Path("/tmp/speed-compile")
LIBS = ["core", "os", "access", "heap", "global", "alloc", "std"]
edits = 0


def timed(cmd, cwd, env=None):
    start = time.perf_counter()
    run = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True)
    took = time.perf_counter() - start
    if run.returncode != 0:
        sys.exit(f"failed: {' '.join(cmd)}\n{run.stdout[-2000:]}\n{run.stderr[-2000:]}")
    return took


def edit(path):
    """Changes the usage line to a text no build has seen. Returns the new text."""
    global edits
    edits += 1
    tag = f"usage {os.getpid()}-{edits}:"
    text = path.read_text()
    new = re.sub(r"usage[^:\n]*:", tag, text, count=1)
    assert new != text, path
    path.write_text(new)
    return tag


def edit_library(path):
    """Adds a one-line function, with a number no build has seen, to the proved library."""
    global edits
    edits += 1
    with path.open("a") as f:
        f.write(f"\n#[total] pub fn edition_{os.getpid()}_{edits}() -> u32 {{ {edits} }}\n")


def encodes(binary):
    run = subprocess.run([binary, "encode"], input=b"foobar", capture_output=True)
    if run.stdout != b"Zm9vYmFy":
        sys.exit(f"{binary} encodes foobar as {run.stdout!r}")


def works(binary, tag):
    run = subprocess.run([binary], capture_output=True, text=True)
    if tag not in run.stderr:
        sys.exit(f"{binary} did not print the new usage line {tag!r}: {run.stderr!r}")


def rattle_with_proofs():
    copy = WORK / "rattle-proved"
    shutil.rmtree(copy, ignore_errors=True)
    shutil.copytree(RATTLE_SRC, copy, symlinks=True, ignore=shutil.ignore_patterns("bazel-*"))
    build = copy / "cli" / "BUILD.bazel"
    build.write_text(build.read_text().replace("    o3 = True,\n", ""))
    main = copy / "cli" / "src" / "main.rs"
    first, again = [], []
    for _ in range(RUNS):
        subprocess.run(["bazel", "clean"], cwd=copy, capture_output=True, check=True)
        tag = edit(main)
        first.append(timed(["bazel", "build", "//cli:cli"], copy))
        works(copy / "bazel-bin" / "cli" / "cli", tag)
    for _ in range(RUNS):
        tag = edit(main)
        again.append(timed(["bazel", "build", "//cli:cli"], copy))
        works(copy / "bazel-bin" / "cli" / "cli", tag)
    library = []
    for _ in range(RUNS):
        edit_library(copy / "src" / "lib.rt")
        library.append(timed(["bazel", "build", "//cli:cli"], copy))
        encodes(copy / "bazel-bin" / "cli" / "cli")
    # The unproved build below takes Rattle's standard library from here, built once, untimed,
    # as Rattle's README describes.
    libs = [f"@rattle//library/{c}" for c in LIBS]
    subprocess.run(["bazel", "build", "--output_groups=code", *libs], cwd=copy, capture_output=True, check=True)
    return first, again, library, copy


def rattle_without_proofs(proved_copy):
    copy = WORK / "rattle-unproved"
    shutil.rmtree(copy, ignore_errors=True)
    shutil.copytree(RATTLE_SRC, copy, symlinks=True, ignore=shutil.ignore_patterns("bazel-*"))
    lib = proved_copy / "bazel-bin" / "external" / "rattle+" / "library"
    out = copy / "cli-unproved"
    cmd = [RATTLE, "build", "--unproved", "--crate-name", "cli", "--output", str(out),
           "--library-crates", ",".join(LIBS), *[f"{c}={lib / c / (c + '.rti')}" for c in LIBS],
           "base64=src/lib.rt,core,std", "cli=cli/src/main.rs,base64,core,std"]
    main = copy / "cli" / "src" / "main.rs"
    first = []
    for _ in range(RUNS):
        out.unlink(missing_ok=True)
        tag = edit(main)
        first.append(timed(cmd, copy))
        works(out, tag)
    again = []
    session = subprocess.Popen(cmd[:2] + ["--incremental"] + cmd[2:], cwd=copy, stdin=subprocess.PIPE,
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)

    def wait_ok():
        for line in session.stdout:
            if line.strip() == "ok":
                return
            if line.strip() == "failed":
                sys.exit("incremental build failed")
        sys.exit("incremental session ended")

    def unchanged_since(stamp):
        # The session rebuilds only when asked (--watch is the mode that watches files), so the
        # binary must not have changed between the edit and the request. This checks it.
        time.sleep(0.5)
        if out.stat().st_mtime_ns != stamp:
            sys.exit("the incremental session rebuilt before it was asked: the timing would be wrong")

    wait_ok()  # its own first build
    for _ in range(RUNS):
        stamp = out.stat().st_mtime_ns
        tag = edit(main)
        unchanged_since(stamp)
        start = time.perf_counter()
        session.stdin.write("\n")
        wait_ok()
        again.append(time.perf_counter() - start)
        works(out, tag)
    library = []
    for _ in range(RUNS):
        stamp = out.stat().st_mtime_ns
        edit_library(copy / "src" / "lib.rt")
        unchanged_since(stamp)
        start = time.perf_counter()
        session.stdin.write("\n")
        wait_ok()
        library.append(time.perf_counter() - start)
        encodes(out)
    session.stdin.close()
    session.wait()
    return first, again, library


def go():
    copy = WORK / "go"
    shutil.rmtree(copy, ignore_errors=True)
    shutil.copytree(HERE / "go", copy)
    env = dict(os.environ, GOTOOLCHAIN="local", GOFLAGS="-mod=mod", GOPATH=str(WORK / "gopath"),
               GOCACHE=str(WORK / "gocache"), GOTELEMETRY="off")
    main = copy / "main.go"
    first, again = [], []
    for _ in range(RUNS):
        shutil.rmtree(WORK / "gocache", ignore_errors=True)
        tag = edit(main)
        first.append(timed([GO, "build", "-o", "b64", "."], copy, env))
        works(copy / "b64", tag)
    for _ in range(RUNS):
        tag = edit(main)
        again.append(timed([GO, "build", "-o", "b64", "."], copy, env))
        works(copy / "b64", tag)
    return first, again


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    results = {}
    first, again, library, proved_copy = rattle_with_proofs()
    results["Rattle with proofs (bazel build)"] = {"first build": first, "edit, then build": again,
                                                   "library edit, then build": library}
    print("Rattle with proofs:", first, again, library, flush=True)
    first, again, library = rattle_without_proofs(proved_copy)
    results["Rattle without proofs (rattle build --unproved)"] = {"first build": first, "edit, then build": again,
                                                                  "library edit, then build": library}
    print("Rattle without proofs:", first, again, library, flush=True)
    first, again = go()
    results["Go (go build)"] = {"first build": first, "edit, then build": again}
    (HERE / "compile.json").write_text(json.dumps(results, indent=2) + "\n")
    for tool, kinds in results.items():
        for kind, times in kinds.items():
            print(f"{tool:50} {kind:26} median {statistics.median(times):9.3f} s   runs "
                  + " ".join(f"{t:.3f}" for t in times))


if __name__ == "__main__":
    main()
