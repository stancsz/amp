"""Optional local contact-sheet test. Needs OpenCV and NumPy."""
from pathlib import Path
import subprocess
import sys
import tempfile
import cv2
import numpy as np

helper = Path(__file__).resolve().parents[1] / "skills/baby-astra-visual/scripts/grid.py"
with tempfile.TemporaryDirectory() as d:
    clip = Path(d) / "demo.avi"
    writer = cv2.VideoWriter(str(clip), cv2.VideoWriter_fourcc(*"MJPG"), 10, (160, 90))
    assert writer.isOpened()
    for i in range(100):
        writer.write(np.full((90, 160, 3), i * 2, np.uint8))
    writer.release()
    for n in (2, 3, 4, 5):
        out = Path(d) / f"{n}.png"
        args = [sys.executable, str(helper), str(clip), str(out), "--n", str(n), "--start", "1", "--end", "9"]
        subprocess.run(args, check=True)
        sheet = cv2.imread(str(out))
        cell = 1280 // n
        assert sheet.shape[:2] == (cell*n, cell*n)
        for i in range(n*n):
            value = int(sheet[i//n*cell+cell//2, i%n*cell+cell//2, 0])
            expected = 2*(10+int((i+0.5)*80/(n*n)))
            assert abs(value-expected) <= 4
    assert subprocess.run(args, capture_output=True).returncode != 0
print("2x2 through 5x5 grid ordering, time window and overwrite protection passed.")
