"""Sparse matrix operations using custom storage, parsing and sorting."""

import sys  # Command-line arguments and error output only.


class InvalidArgument(ValueError):
    """Raised when an input file has an invalid format."""


def wrong_format():
    raise InvalidArgument("Input file has wrong format")


def whitespace(ch):
    return ch in " \t\r\n\v\f"


class Parser:
    """Read tokens from a single line without regular expressions."""

    def __init__(self, line):
        self.line = line
        self.pos = 0

    def skip(self):
        while self.pos < len(self.line) and whitespace(self.line[self.pos]):
            self.pos += 1

    def end(self):
        self.skip()
        return self.pos == len(self.line)

    def expect(self, token):
        self.skip()
        for ch in token:
            if self.pos >= len(self.line) or self.line[self.pos] != ch:
                wrong_format()
            self.pos += 1

    def number(self):
        self.skip()
        sign = 1
        if self.pos < len(self.line) and self.line[self.pos] in "+-":
            if self.line[self.pos] == "-":
                sign = -1
            self.pos += 1
        start = self.pos
        value = 0
        while self.pos < len(self.line):
            ch = self.line[self.pos]
            if ch < "0" or ch > "9":
                break
            value = value * 10 + ord(ch) - ord("0")
            self.pos += 1
        if self.pos == start:
            wrong_format()
        return sign * value


def before(a, b):
    return a[0] < b[0] or (a[0] == b[0] and a[1] < b[1])


def sort_entries(entries):
    """Stable bottom-up merge sort by row and column."""
    size = len(entries)
    temp = [None] * size
    width = 1
    while width < size:
        start = 0
        while start < size:
            mid = start + width
            if mid > size:
                mid = size
            end = mid + width
            if end > size:
                end = size
            i, j, k = start, mid, start
            while i < mid and j < end:
                if before(entries[j], entries[i]):
                    temp[k] = entries[j]
                    j += 1
                else:
                    temp[k] = entries[i]
                    i += 1
                k += 1
            while i < mid:
                temp[k] = entries[i]
                i += 1
                k += 1
            while j < end:
                temp[k] = entries[j]
                j += 1
                k += 1
            start = end
        entries, temp = temp, entries
        width *= 2
    return entries


class Accumulator:
    """Open-addressed coordinate table used while multiplying."""

    def __init__(self):
        self.slots = [None] * 16
        self.used = 0

    def position(self, row, col):
        size = len(self.slots)
        index = ((row * 73856093) ^ (col * 19349663)) % size
        while self.slots[index] is not None:
            item = self.slots[index]
            if item[0] == row and item[1] == col:
                break
            index = (index + 1) % size
        return index

    def grow(self):
        old = self.slots
        self.slots = [None] * (len(old) * 2)
        for item in old:
            if item is not None:
                self.slots[self.position(item[0], item[1])] = item

    def add(self, row, col, value):
        if (self.used + 1) * 2 >= len(self.slots):
            self.grow()
        index = self.position(row, col)
        old = self.slots[index]
        if old is None:
            self.slots[index] = (row, col, value)
            self.used += 1
        else:
            self.slots[index] = (row, col, old[2] + value)


class SparseMatrix:
    """Store nonzero entries in row-major order."""

    def __init__(self, rows, cols=None):
        self.entries = []
        if cols is None:
            self.rows = 0
            self.cols = 0
            self.load(rows)
        else:
            if rows < 0 or cols < 0:
                raise ValueError("Invalid matrix dimensions")
            self.rows = rows
            self.cols = cols

    def load(self, path):
        skipped = 0
        with open(path, "r", encoding="utf-8-sig") as source:
            field = 0
            for line in source:
                parser = Parser(line)
                if parser.end():
                    continue
                if field < 2:
                    parser.expect("rows" if field == 0 else "cols")
                    parser.expect("=")
                    dimension = parser.number()
                    if dimension < 0 or not parser.end():
                        wrong_format()
                    if field == 0:
                        self.rows = dimension
                    else:
                        self.cols = dimension
                    field += 1
                    continue
                parser.expect("(")
                row = parser.number()
                parser.expect(",")
                col = parser.number()
                parser.expect(",")
                value = parser.number()
                parser.expect(")")
                if not parser.end():
                    wrong_format()
                # The supplied samples contain coordinates at column == cols.
                # Keep the declared dimensions and report discarded entries.
                if row < 0 or row >= self.rows or col < 0 or col >= self.cols:
                    skipped += 1
                    continue
                self.entries.append((row, col, value))
            if field != 2:
                wrong_format()
        if skipped:
            print("Warning: " + str(skipped) + " out-of-range entries skipped in " + str(path),
                  file=sys.stderr)
        ordered = sort_entries(self.entries)
        self.entries = []
        i = 0
        while i < len(ordered):
            j = i + 1
            while j < len(ordered) and ordered[j][0] == ordered[i][0] and ordered[j][1] == ordered[i][1]:
                j += 1
            # Stable sorting preserves the last value for duplicate coordinates.
            if ordered[j - 1][2] != 0:
                self.entries.append(ordered[j - 1])
            i = j

    def lower(self, row, col):
        lo, hi = 0, len(self.entries)
        while lo < hi:
            mid = (lo + hi) // 2
            item = self.entries[mid]
            if item[0] < row or (item[0] == row and item[1] < col):
                lo = mid + 1
            else:
                hi = mid
        return lo

    def bounds(self, row, col):
        if row < 0 or row >= self.rows or col < 0 or col >= self.cols:
            raise IndexError("Matrix index out of bounds")

    def getElement(self, row, col):
        self.bounds(row, col)
        index = self.lower(row, col)
        if index < len(self.entries):
            item = self.entries[index]
            if item[0] == row and item[1] == col:
                return item[2]
        return 0

    def setElement(self, row, col, value):
        self.bounds(row, col)
        index = self.lower(row, col)
        exists = index < len(self.entries) and self.entries[index][0] == row and self.entries[index][1] == col
        if exists:
            if value:
                self.entries[index] = (row, col, value)
            else:
                # Shift entries left to remove the zero.
                while index + 1 < len(self.entries):
                    self.entries[index] = self.entries[index + 1]
                    index += 1
                self.entries.pop()
        elif value:
            self.entries.append(None)
            j = len(self.entries) - 1
            while j > index:
                self.entries[j] = self.entries[j - 1]
                j -= 1
            self.entries[index] = (row, col, value)

    def combine(self, other, sign):
        if self.rows != other.rows or self.cols != other.cols:
            raise ValueError("Matrix dimensions must match")
        result = SparseMatrix(self.rows, self.cols)
        i, j = 0, 0
        a, b = self.entries, other.entries
        while i < len(a) or j < len(b):
            if j == len(b) or (i < len(a) and before(a[i], b[j])):
                item = a[i]
                i += 1
            elif i == len(a) or before(b[j], a[i]):
                item = (b[j][0], b[j][1], sign * b[j][2])
                j += 1
            else:
                item = (a[i][0], a[i][1], a[i][2] + sign * b[j][2])
                i += 1
                j += 1
            if item[2] != 0:
                result.entries.append(item)
        return result

    def add(self, other):
        return self.combine(other, 1)

    def subtract(self, other):
        return self.combine(other, -1)

    def multiply(self, other):
        if self.cols != other.rows:
            raise ValueError("Incompatible multiplication dimensions")
        result = SparseMatrix(self.rows, other.cols)
        sums = Accumulator()
        for row, inner, value in self.entries:
            j = other.lower(inner, 0)
            while j < len(other.entries) and other.entries[j][0] == inner:
                _, col, right = other.entries[j]
                sums.add(row, col, value * right)
                j += 1
        for item in sums.slots:
            if item is not None and item[2] != 0:
                result.entries.append(item)
        result.entries = sort_entries(result.entries)
        return result

    def save(self, path):
        with open(path, "w", encoding="utf-8") as out:
            out.write("rows=" + str(self.rows) + "\ncols=" + str(self.cols) + "\n")
            for row, col, value in self.entries:
                out.write("(" + str(row) + ", " + str(col) + ", " + str(value) + ")\n")


def main():
    if len(sys.argv) == 5:
        choice, first, second, output = sys.argv[1:]
    elif len(sys.argv) == 1:
        print("1. Add\n2. Subtract\n3. Multiply")
        choice = input("Choice: ").strip()
        first = input("First input path: ").strip()
        second = input("Second input path: ").strip()
        output = input("Output path: ").strip()
    else:
        raise ValueError("Usage: python main.py [1|2|3 first_file second_file output_file]")
    if choice != "1" and choice != "2" and choice != "3":
        raise ValueError("Operation must be 1, 2 or 3")
    a, b = SparseMatrix(first), SparseMatrix(second)
    if choice == "1":
        result = a.add(b)
    elif choice == "2":
        result = a.subtract(b)
    else:
        result = a.multiply(b)
    result.save(output)
    print("Result saved.")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, IndexError, OSError, EOFError) as error:
        print(str(error), file=sys.stderr)
        sys.exit(1)
