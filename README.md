# Design and Analysis of Algorithms (DAA) — Group Project (Fall 2026)

Syed Mawahid (24K-1041) · Naheel Muhammad Siddiqui (24K-0830) · Muhammad Sohaib (24K-0577)

| Phase | Deliverable | Due | Document |
|---|---|---|---|
| Submission 1 | Part 1: divide-and-conquer implementations and analysis | 22 Oct 2026 | submitted as `DAA_part1_1041_0577_0830.zip` |
| Submission 2 | Parts 2–4: datasets, application, GUI | 10 Nov 2026 | `docs/DAA_part2_1041_0830_0577.docx` |
| Submission 3 | Part 5: 3-page report | 20 Nov 2026 | `docs/DAA_part3_1041_0830_0577.docx` |

## Setup

Python 3.10 or newer. `pip install -r requirements.txt` (Part 1 itself needs no packages).

## Commands

```
python -m part1.run_part1               # Part 1: menu of all problems, n >= 10, random or typed input
python -m part1.benchmark               # Part 1: measured operation counts vs. formulas

python -m part2.generate_datasets       # Part 2: regenerate the 20 dataset files (seeded)
python -m part2.apply_algorithms        # Part 3: run both algorithms on every file -> results/
python gui/run_gui.py [file.txt]        # Part 4: the visualizer

python -m pytest                        # all tests (algorithms, file parsing, GUI smoke tests)
```

## Layout

```
part1/                 Part 1 algorithms (a)–(h), one module each, plus benchmark.py
part2/
  closest_pair.py      2-D closest pair, O(n log n), with step trace and independent verifier
  karatsuba.py         Karatsuba multiplication on decimal limbs, with recursion tree
  dataset_io.py        validated reading/writing of dataset files
  generate_datasets.py Part 2 generator (seeds, distributions)
  apply_algorithms.py  Part 3 runner: CSV results, solution files, figures
gui/                   Part 4 Tkinter application (app, closest-pair, multiplication, benchmark tabs)
datasets/              10 closest-pair + 10 integer-multiplication files, manifest.csv
results/               *_results.csv, solutions/, figures/
docs/                  the report, the Submission 2 document and the presentation
tests/                 test_part1.py, test_part2.py, test_gui.py
```
