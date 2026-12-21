"""Run the Python implementation against the included fixtures."""
import pathlib
import subprocess
import sys
import tempfile

root = pathlib.Path(__file__).resolve().parents[1]
program = root / "code" / "src" / "main.py"
exe = [sys.executable, str(program)]
samples = root / "sample_inputs"

with tempfile.TemporaryDirectory() as directory:
    output = pathlib.Path(directory) / "result.txt"
    for operation, second, expected in [
        ("1", "b.txt", "add.txt"),
        ("2", "b.txt", "subtract.txt"),
        ("3", "c.txt", "multiply.txt"),
    ]:
        subprocess.run([*exe, operation, samples / "a.txt", samples / second, output], check=True)
        assert output.read_text() == (root / "expected" / expected).read_text()

    invalid = pathlib.Path(directory) / "invalid.txt"
    for content in [
        "rows=2\ncols=3\n[0, 1, 2]\n",
        "rows=2\ncols=3\n(0, 1, 2.5)\n",
    ]:
        invalid.write_text(content)
        run = subprocess.run([*exe, "1", invalid, samples / "b.txt", output],
                             capture_output=True, text=True)
        assert run.returncode != 0 and "Input file has wrong format" in run.stderr

    invalid.write_text("  rows = 2  \n\n cols = 3\n ( 0 , 0 , 1 ) \n(0,0,2)\n")
    subprocess.run([*exe, "1", invalid, samples / "b.txt", output], check=True)
    assert output.read_text() == "rows=2\ncols=3\n(0, 1, 4)\n(1, 1, 5)\n"
    invalid.write_text("rows=2\ncols=3\n(2, 1, 2)\n")
    run = subprocess.run([*exe, "1", invalid, samples / "b.txt", output],
                         capture_output=True, text=True)
    assert run.returncode == 0 and "out-of-range entries skipped" in run.stderr
    run = subprocess.run([*exe, "3", samples / "a.txt", samples / "b.txt", output],
                         capture_output=True, text=True)
    assert run.returncode != 0 and "dimensions" in run.stderr

print("All tests passed.")
