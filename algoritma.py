from dataclasses import dataclass
from random import Random
from statistics import median
import sys
from time import perf_counter_ns

ALGORITHMS = ("Iterative", "Recursive")
MODES = (*ALGORITHMS, "Compare Both")
CASES = ("Ascending", "Random", "Descending")
MAX_SIZE = 1000

#satu frame per putaran rekursif, ditambah frame pemanggil aplikasi.
if sys.getrecursionlimit() < MAX_SIZE + 200:
    sys.setrecursionlimit(MAX_SIZE + 200)

@dataclass
class Step:
    values: list[int]
    pair: int
    turn: int
    comparisons: int
    swaps: int
    action: str

def bubble_pass(values, end, descending, trace, turn, counts):
    changed = False
    for i in range(end):
        wrong = values[i] < values[i + 1] if descending else values[i] > values[i + 1]
        if trace is not None:
            counts[0] += 1
            trace.append(Step(values.copy(), i, turn, *counts, "Bandingkan"))
        if wrong:
            values[i], values[i + 1] = values[i + 1], values[i]
            changed = True
            if trace is not None:
                counts[1] += 1
                trace.append(Step(values.copy(), i, turn, *counts, "Tukar"))
    return changed

def iterative(values, descending=False, trace=None):
    counts = [0, 0]
    for end in range(len(values) - 1, 0, -1):
        if not bubble_pass(values, end, descending, trace, len(values) - end, counts):
            break

def recursive(values, descending=False, trace=None):
    counts = [0, 0]

    def visit(end):
        if end > 0 and bubble_pass(values, end, descending, trace, len(values) - end, counts):
            visit(end - 1)

    visit(len(values) - 1)

SORTS = dict(zip(ALGORITHMS, (iterative, recursive)))

def dataset(size, case):
    if not 1 <= size <= MAX_SIZE or case not in CASES:
        raise ValueError("Pilih ukuran 1–1000 dan skenario yang tersedia.")
    values = list(range(1, size + 1))
    if case == "Descending":
        values.reverse()
    elif case == "Random":
        Random(size + 31).shuffle(values)
    return values

def measure(sort, values, expected, descending=False):
    durations = []
    for attempt in range(6):
        sample = values.copy()
        start = perf_counter_ns()
        sort(sample, descending)
        elapsed = perf_counter_ns() - start
        if sample != expected:
            raise ValueError("Hasil Bubble Sort berbeda dari urutan acuan.")
        if attempt:
            durations.append(elapsed)
    return median(durations) / 1_000_000

def benchmark(size, case, mode):
    if mode not in MODES:
        raise ValueError("Pilihan algoritma tidak dikenal.")
    values = dataset(size, case)
    expected = sorted(values)
    times = {name: measure(sort, values, expected)
            for name, sort in SORTS.items() if mode in (name, "Compare Both")}
    return {"n": size, "case": case, **times}