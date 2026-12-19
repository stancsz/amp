"""Local video contact sheet. Requires opencv-python-headless and numpy."""
import argparse
import math
from pathlib import Path

import cv2
import numpy as np


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--n", type=int, choices=range(2, 6), default=3)
    parser.add_argument("--start", type=float, default=0)
    parser.add_argument("--end", type=float)
    args = parser.parse_args()
    if not args.source.is_file() or args.output.suffix.lower() != ".png":
        parser.error("Choose a local video file and a new .png output")
    if args.source.suffix.lower() not in {".mp4", ".mov", ".avi", ".mkv", ".webm"}:
        parser.error("Unsupported video extension")
    n = args.n
    cap = cv2.VideoCapture(str(args.source.resolve()))
    try:
        fps = cap.get(cv2.CAP_PROP_FPS)
        count = cap.get(cv2.CAP_PROP_FRAME_COUNT)
        if not cap.isOpened() or not all(math.isfinite(x) and x > 0 for x in (fps, count)):
            parser.error("Missing frame count or rate")
        end = args.end if args.end is not None else count / fps
        if not 0 <= args.start < end <= count / fps + 1e-6:
            parser.error("Choose a time range within the video")
        first = math.ceil(args.start * fps)
        stop = min(int(count), math.ceil(end * fps))
        if stop - first < n*n:
            parser.error("Too few frames for this grid. Reduce N or extend the interval.")
        cell = 1280 // n
        sheet = np.zeros((cell*n, cell*n, 3), dtype=np.uint8)
        for i in range(n*n):
            frame_id = first + int((i + 0.5) * (stop - first) / (n*n))
            if not cap.set(cv2.CAP_PROP_POS_FRAMES, frame_id):
                parser.error("This video is not seekable")
            ok, frame = cap.read()
            if not ok:
                parser.error("Could not read a sample")
            h, w = frame.shape[:2]
            scale = min(cell / w, (cell-26) / h)
            width, height = max(1, round(w*scale)), max(1, round(h*scale))
            x = i % n * cell
            y = i // n * cell
            left, top = x + (cell-width)//2, y + (cell-26-height)//2
            sheet[top:top+height, left:left+width] = cv2.resize(
                frame, (width, height), interpolation=cv2.INTER_AREA)
            cv2.putText(sheet, f"{i+1}   ~{frame_id/fps:.2f}s", (x+8, y+cell-7),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.54, (255, 255, 255), 1, cv2.LINE_AA)
        ok, encoded = cv2.imencode(".png", sheet)
        if not ok:
            parser.error("PNG encoding failed")
        with args.output.open("xb") as out:
            out.write(encoded.tobytes())
    finally:
        cap.release()


if __name__ == "__main__":
    main()
