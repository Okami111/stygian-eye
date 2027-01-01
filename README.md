# Stygian Eye

A hostile red eye built entirely from text characters. It opens, looks around, blinks, then locks onto you as its slit pupil narrows and the picture starts to glitch.

<p align="center">
  <img src="media/stygian-eye.png" alt="Still image: a red eye with a vertical slit pupil, drawn in letters and symbols on black" width="49%">
  <a href="media/stygian-eye.mp4"><img src="media/stygian-eye.gif" alt="Animation of the eye opening, glancing around, blinking and staring straight ahead" width="49%"></a>
</p>

[Watch the full-quality video (MP4)](media/stygian-eye.mp4)

## Run it

You need Python 3 with NumPy and Pillow.

```bash
git clone https://github.com/Okami111/stygian-eye.git
cd stygian-eye
pip install numpy pillow
python3 ascii_eye_menacing.py
```

On Windows, use `python` instead of `python3`.

This saves `ascii_eye_menacing.png` and `ascii_eye_menacing.gif` in the current folder.

| Option | What it does |
| --- | --- |
| `--mp4` | Also saves an MP4 (needs [ffmpeg](https://ffmpeg.org)) |
| `--still 0.8` | Saves one frame only, from `0` (start) to `1` (end) |
| `--out DIR` | Saves the files to another folder |

## How it works

The frame is a grid of character cells. For every frame, geometry decides which part of the eye each cell belongs to:

- **Lids:** two curves, with the upper one dipping toward the center so the eye looks angry
- **Iris:** an ellipse with radial streaks and a glowing rim
- **Pupil:** a narrow vertical slit, left empty
- **Sclera:** ash grey, with red veins creeping in
- **Brow and lashes:** a heavy ridge and sparse strokes above the lid

Each cell's brightness then picks a character from the ramp `.:;FLC#M@`, dark to bright. Blinking, gaze, pupil width and a slow zoom are all driven by time, with drifting embers and glitch bands on top.

## Make it yours

These are near the top of `ascii_eye_menacing.py`:

| Setting | Controls |
| --- | --- |
| `RAMP` | The characters used, dark to bright |
| `WIDTH`, `HEIGHT` | Frame size (540×960 by default) |
| `FPS`, `DURATION` | Frame rate and length in seconds |
| `CELL_W`, `CELL_H` | Spacing of the character grid |

Colors and the on-screen text are set in `render()`.
