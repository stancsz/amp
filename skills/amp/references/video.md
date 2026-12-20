# Sampling a video as an N×N contact sheet

Consult when the order of events is ambiguous and changes the decision. Skip advice for a state proven by one frame. For continuity inspect the entire claimed interval locally.

Use a local, authorized video and a reviewed time window. Run the helper from the amp installation directory with Python 3.10+, NumPy and OpenCV (opencv-python-headless is sufficient). No video service or upload is needed.

```sh
python scripts/grid.py clip.mp4 sheet.png --n 3 --start 2 --end 11
```

This example creates nine samples centered at roughly 2.5, 3.5, …, 10.5 seconds. Omit both time flags for the full clip. Use a fresh output name. The script never overwrites an existing sheet.

1. Choose 2×2 for fine UI detail, 3×3 for an overview or 4×4 to 5×5 for broader motion. Read left to right, then top to bottom. Each frame retains its aspect ratio.
2. Check the selected tiles locally and remove private content before sharing. Attach the PNG using `--attach sheet.png` with a request such as “Between which two numbered tiles does the dialog disappear?” The original video stays local.
3. Treat labels as approximate source seconds based on nominal frame rate. Verify the original interval, especially for variable frame rate or fast actions. Narrow that window and resample for finer inspection. A sheet cannot prove continuity or exact event timing.
4. For sound, provide a separately authorized short PCM WAV excerpt and its source offset. The contact sheet contains no audio.
