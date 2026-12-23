# Wotagei Tools

This repository contains a collection of tools useful for wotagei projects. They are designed to help with assembling practice videos and creating long exposures.

## Light Eater: Long Exposures
<img width="500" alt="image" src="https://github.com/user-attachments/assets/91010632-e7cd-4c13-bd99-9cfe36bbcafc" />

Light eater is a tool that processes video files to create long exposure images. It extracts frames from the video and merges them together to produce a single image that captures light trails. Useful for creating thumbnails and promo media.

### Usage
To use Light Eater, run the following command:
```
light-eater input_video.mp4 mm:ss+ff mm:ss+ff --output output_image.jpg
```
Where:
- `input_video.mp4` is the path to the input video file.
- `mm:ss+ff` is the start timestamp in the format 'MM:SS+FF' (with optional frame offset).
- `mm:ss+ff` is the end timestamp in the format 'MM:SS+FF' (with optional frame offset).
- `--output output_image.jpg` is an optional argument to specify the output image file name (default is `output.jpg`)

### Timestamp format
The most general form of the timestamp format is `HH:MM:SS[+/-FF]`, where:

- `HH` is the hour (00-23)
- `MM` is the minute (00-59)
- `SS` is the second (00-59)
- `FF` is the frame (00-59)
- `[+/-FF]` is an optional frame offset (positive or negative)

For example:
- `00:01:30` represents 1 minute and 30 seconds.
- `00:01:30+15` represents 1 minute, 30 seconds, plus 15 frames.
- `00:01:30-10` represents 1 minute, 30 seconds, minus 10 frames.

## Rapid Crow: BPM Adjustment for Practice Videos
Rapid crow is a tool that adjusts the BPM of reference waza videos with a known BPM to match the BPM for a desired song. It simply rescales the clip speed to match the desired BPM. Useful for assembling practice videos.

(not built yet)

## TTHK: Video/Audio Synchronization
TTHK is a tool that overlays an audio track onto a recorded video with the same audio playing in the background. It automatically determines the offset to synchronize the two tracks. Useful for project editing.

## Muramasa: Slash Your Video Size
Muramasa re-encodes your video to reduce its size so that you can e.g. upload it to Discord. It uses a two-pass encoding scheme to hit a target file size.

# Setup
Requirements:
- Python 3.11 or higher

## Steps - Typical Python Install
1. Download the files from the repository;
2. Create a [virtual environment](https://docs.python.org/3/library/venv.html) and activate it;
3. Install the repo as a package with `pip install -e .` in the root directory of the repo;
4. Run the tools from the command line using `light-eater` or `rapid-crow`.

If you are on Linux or WSL, you can make these commands accessible from anywhere by adding the virtual environment's `bin` directory to your PATH.

## Alternative Steps with `uv`
I highly recommend using [`uv`](https://github.com/astral-sh/uv) to expedite this process.

Simply run
```
uv tool install git+https://github.com/itchono/wota-tools.git
```

The commands `light-eater` and `rapid-crow` will be available in your shell after installation.
