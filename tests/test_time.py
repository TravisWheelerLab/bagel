"""Tests for bin/bagel-time."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BAGEL_TIME = str(ROOT / "bin" / "bagel-time")

# Allocate about 100 MB and write to every page so the pages are resident, then
# wait. Building the buffer from a bytes object would hold two copies for a
# moment, and the process's own peak would then be 200 MB.
HOLD = ("b = bytearray(100_000_000); b[::4096] = b'x' * len(b[::4096]); "
        "import time; time.sleep(2)")


def run_timed(tmp_path, command, interval="0.1"):
    out = tmp_path / "out.time"
    proc = subprocess.run(
        [BAGEL_TIME, "-o", str(out), "--interval", interval, "--"] + command,
        capture_output=True, text=True, timeout=60,
    )
    fields = dict(line.split("\t") for line in out.read_text().splitlines())
    return proc, fields


def test_concurrent_processes_are_summed(tmp_path):
    script = (
        "import subprocess, sys\n"
        f"ps = [subprocess.Popen([sys.executable, '-c', {HOLD!r}]) for _ in range(4)]\n"
        "[p.wait() for p in ps]\n"
    )
    proc, f = run_timed(tmp_path, [sys.executable, "-c", script])
    assert proc.returncode == 0
    total = float(f["peak_total_gb"])
    # Four processes of about 0.093 GB (100 MB) each.
    assert 0.35 <= total <= 0.6, f
    assert total > 2 * float(f["peak_single_process_gb"]), f
    assert int(f["peak_processes"]) >= 4
    assert int(f["samples"]) >= 5


def test_exit_status_passed_through(tmp_path):
    proc, f = run_timed(tmp_path, ["sh", "-c", "exit 7"])
    assert proc.returncode == 7
    assert f["exit_status"] == "7"
    assert float(f["wall_s"]) >= 0


def test_signal_death_status(tmp_path):
    proc, f = run_timed(tmp_path, ["sh", "-c", "kill -9 $$"])
    assert proc.returncode == 137
    assert f["exit_status"] == "137"


def test_wall_and_cpu(tmp_path):
    script = "import time\nt = time.time()\nwhile time.time() - t < 1.0: pass\n"
    proc, f = run_timed(tmp_path, [sys.executable, "-c", script])
    assert proc.returncode == 0
    assert 1.0 <= float(f["wall_s"]) < 3.0, f
    assert 0.8 <= float(f["cpu_s"]) < 2.5, f
    assert abs(float(f["cpu_s"]) - float(f["user_s"]) - float(f["system_s"])) < 0.02


def test_orphaned_grandchild_is_counted(tmp_path):
    # The shell subshell runs the allocator in the background and the shell
    # waits for it, so the allocator is a grandchild of bagel-time.
    cmd = f"( {sys.executable} -c \"{HOLD}\" ) & wait"
    proc, f = run_timed(tmp_path, ["sh", "-c", cmd])
    assert proc.returncode == 0
    assert float(f["peak_total_gb"]) >= 0.08, f
