import argparse

from algoritma import ALGORITHMS, CASES, MAX_SIZE, MODES, benchmark

def main():
    parser = argparse.ArgumentParser(description="Finance Tracker | Perbandingan Bubble Sort")
    parser.add_argument("--ukuran", nargs="+", type=int, default=[1, 10, 20, 100, 1000])
    parser.add_argument("--algoritma", choices=MODES, default="Compare Both")
    parser.add_argument("--kasus", choices=CASES, default="Random")
    args = parser.parse_args()
    if any(n < 1 or n > MAX_SIZE for n in args.ukuran):
        parser.error("Ukuran masukan harus antara 1 dan 1000.")
    print(f"Bubble Sort | {args.kasus} | median 5 pengukuran setelah 1 pemanasan")
    print(f"{'n':>6}  {'Iterative (ms)':>16}  {'Recursive (ms)':>16}")
    for n in sorted(set(args.ukuran)):
        row = benchmark(n, args.kasus, args.algoritma)
        times = [f"{row[k]:.6f}" if k in row else "-" for k in ALGORITHMS]
        print(f"{n:6}  {times[0]:>16}  {times[1]:>16}")

if __name__ == "__main__":
    main()