"""CS302 Design and Analysis of Algorithms - Project Part 1 (Submission 1).

Run:  python run_part1.py
"""
import sys

from . import (a_max_min, b_power, benchmark, c_inversions, d_quicksort,
                   e_closest_pair_1d, f_unimodal_peak, g_stock_trading,
                   h1_median_two_databases, h2_significant_inversions,
                   h3_card_equivalence)

MENU = [
    ("a", "Largest and smallest element (Levitin 5.1.2)", a_max_min.demo),
    ("b", "Exponentiation a^n (Levitin 5.1.3)", b_power.demo),
    ("c", "Counting inversions (Levitin 5.1.9)", c_inversions.demo),
    ("d", "Quicksort best/worst case (Levitin 5.2)", d_quicksort.demo),
    ("e", "1-D closest pair (Levitin 5.5.1)", e_closest_pair_1d.demo),
    ("f", "Unimodal array peak (Kleinberg Solved Ex. 1)", f_unimodal_peak.demo),
    ("g", "Best buy/sell days (Kleinberg Solved Ex. 2)", g_stock_trading.demo),
    ("h1", "Median of two databases (Kleinberg Ex. 1)", h1_median_two_databases.demo),
    ("h2", "Significant inversions (Kleinberg Ex. 2)", h2_significant_inversions.demo),
    ("h3", "Bank card equivalence (Kleinberg Ex. 3)", h3_card_equivalence.demo),
    ("bench", "Benchmark: measured counts vs. formulas", benchmark.run),
]


def main():
    actions = {key: fn for key, _, fn in MENU}
    while True:
        print("\nCS302 Project - Part 1: Divide and Conquer")
        for key, title, _ in MENU:
            print(f"  {key:>5}  {title}")
        print("      q  Quit")
        choice = input("Choose: ").strip().lower()
        if choice in ("q", "quit", "exit"):
            return
        action = actions.get(choice)
        if action is None:
            print("Unknown choice.")
            continue
        try:
            action()
        except KeyboardInterrupt:
            print("\n(cancelled)")
        input("\nPress Enter to return to the menu...")


if __name__ == "__main__":
    try:
        main()
    except (EOFError, KeyboardInterrupt):
        print()
        sys.exit(0)
