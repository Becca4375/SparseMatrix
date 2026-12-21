# Sparse matrix operations

The solution uses Python 3. It stores nonzero coordinates in row-major order and implements parsing, merge sort, binary search and a hash table for multiplication. No third-party packages, regular expressions or standard library data structures are used. The `sys` module provides command-line arguments and error output.

## Run

From the workspace root, start the interactive menu.

    python dsa/sparse_matrix/code/src/main.py

Alternatively, supply the operation and paths directly.

    python dsa/sparse_matrix/code/src/main.py 1 dsa/sparse_matrix/sample_inputs/a.txt dsa/sparse_matrix/sample_inputs/b.txt result.txt
    python dsa/sparse_matrix/code/src/main.py 2 dsa/sparse_matrix/sample_inputs/a.txt dsa/sparse_matrix/sample_inputs/b.txt result.txt
    python dsa/sparse_matrix/code/src/main.py 3 dsa/sparse_matrix/sample_inputs/a.txt dsa/sparse_matrix/sample_inputs/c.txt result.txt

Operations 1, 2 and 3 perform addition, subtraction and multiplication respectively. The result uses the input coordinate format.

## Format and behavior

The first two nonblank lines contain `rows=N` and `cols=M`. Each following nonblank line contains `(row, col, value)` with zero-based coordinates and integer values. Whitespace between tokens is accepted. Invalid syntax raises `InvalidArgument` with the message `Input file has wrong format`. This Python exception serves the role of the requested invalid-argument exception. Repeated coordinates use the last value. Explicit zeros are discarded.

The supplied samples contain some column indices equal to the declared column count. The loader preserves the declared dimensions, skips out-of-range coordinates and reports the number skipped to standard error. Results therefore exclude those entries.

Addition and subtraction require equal dimensions. Multiplication requires the first column count to equal the second row count. Python integers support arbitrary precision.

The `easy_sample_*.txt` files were provided by the user. The smaller `a.txt`, `b.txt` and `c.txt` inputs and their expected outputs are locally created examples.

## Storage and complexity

Loading uses stable merge sort. Lookup takes logarithmic time, and insertion or deletion can shift remaining entries. Addition and subtraction merge sorted arrays in linear time. Multiplication visits matching rows of the second matrix and accumulates products in a custom open-addressed hash table. The result is sorted before writing.

## Tests

    python dsa/sparse_matrix/tests/test_matrix.py
