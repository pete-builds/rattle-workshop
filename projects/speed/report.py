"""Prints the tables for RESULTS.md from compile.json and run.json, so no number is typed by hand."""

import json
import pathlib
import statistics

HERE = pathlib.Path(__file__).resolve().parent


def seconds(t):
    return f"{t * 1000:.1f} ms" if t < 1 else f"{t:.2f} s"


def compile_table():
    data = json.loads((HERE / "compile.json").read_text())
    kinds = ["first build", "edit, then build", "library edit, then build"]
    print("| Measured, median of 5 | First build | Edit to the program, then build | Edit to the proved library, then build |")
    print("|---|---|---|---|")
    for tool, results in data.items():
        cells = [seconds(statistics.median(results[k])) if k in results else "(not applicable)" for k in kinds]
        print(f"| {tool} | " + " | ".join(cells) + " |")


def run_table():
    data = json.loads((HERE / "run.json").read_text())
    for size, tools in data.items():
        mib = int(size.split()[0])
        print(f"\n**{size} of random bytes** (measured, median of 5; speed is MiB of original data per second)\n")
        print("| Tool | Encode | Decode |")
        print("|---|---|---|")
        for tool, modes in tools.items():
            cells = []
            for mode in ("encode", "decode"):
                m = statistics.median(modes[mode])
                cells.append(f"{seconds(m)} ({mib / m:,.0f} MiB/s)")
            print(f"| {tool} | " + " | ".join(cells) + " |")


if __name__ == "__main__":
    compile_table()
    run_table()
