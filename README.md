# Wotagei Tools

This repository contains a collection of tools useful for wotagei projects. They are designed to help with assembling practice videos and creating long exposures.

## Light Eater: Long Exposure Light Trails
<img width="500" alt="image" src="https://github.com/user-attachments/assets/91010632-e7cd-4c13-bd99-9cfe36bbcafc" />

Light eater is a tool that processes video files to create artificial long exposure images. It extracts frames from the video and merges them together to produce a single image that captures light trails. Useful for creating thumbnails and promo media.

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

## TTHK: Video/Audio Time Sync
<img width="500" alt="image" src="https://github.com/user-attachments/assets/dc3752cc-3a9e-49e9-81bb-7f958cce1748" />

TTHK replaces the audio in a recorded video with a reference track. It extracts the first audio stream from the video as the reference and compares it with the supplied audio track. The outputted video can be used directly in a final video. We also provide the offset in seconds if you want to manually adjust the audio in a video editor.

### Typical Case
TTHK can often find the offset automatically:

```
tthk camera_video.mp4 clean_audio.mp3 redubbed_video.mp4
```

Use this when your video has a clear recording of the reference audio.

### Advanced Usage
If your recording is too noisy for automatic detection to work, there are two main options:
1. Adjusting the bandpass filtering parameters (easier)
2. Manual selection of the cross-correlation peak (harder)

The general form of the command for TTHK is
```
tthk camera_video.mp4 clean_audio.wav redubbed_video.mp4 --sr 16000 --bandpass 300 7000 --manual
```

- `--sr SAMPLE_RATE` sets the common sample rate used for analysis (default: 16000 Hz).
- `--bandpass LOWER_Hz UPPER_Hz` sets the frequency range retained for matching (default: 300-7000 Hz). Use `--bandpass 0 0` to disable filtering. Cutoff frequencies must be below the Nyquist frequency, half the chosen sample rate.
- `--manual` opens a plot of the absolute cross-correlation. The automatic best match is selected initially. Click near the desired match to select the strongest peak within about three seconds of that point, then close the plot to confirm. This requires an interactive display.

### Bandpass Filtering
Bandpass filtering cuts off all audio below and above a particular frequency range. TTHK default to 300-7000 Hz, which works well in most cases. However, you may have cases where you have extra low basslines (in which case, decrease the lower bound) or higher vocals (in which case, increase the upper bound). You can also disable filtering entirely with `--bandpass 0 0`.

### Manual Peak Selection
TTHK uses a method called GCC-PHAT to test a range of offsets and find the one that maximizes the similarity between the two audio tracks. We measure similarity using a quantity called the cross correlation. The automatic mode selects the highest peak across all possible shift values. Manual mode lets you select a particular peak when repeated or noisy audio makes the automatic choice ambiguous.

## Muramasa: Slash Your Video Size
Muramasa re-encodes your video to reduce its size so that you can e.g. upload it to Discord. It uses two-pass encoding to target a file size and PyAV for video processing, so it does not require the `ffmpeg` command-line executable.

### Usage
Typical usage for uploading to Discord will look like
```
muramasa input_video.mp4 output_video.mp4
```

The more general case is
```
muramasa input_video.mp4 output_video.mp4 --size 10 --preset 720p --fps 30
```

`--size` is the target size in MB. Supported presets are `360p`, `480p`, `720p`, `1080p`, `1440p`, and `4k`. The default output is 10 MB at 720p and 30 FPS.

## Rapid Crow: BPM Adjustment for Practice Videos
Rapid crow is a tool that adjusts the BPM of reference waza videos with a known BPM to match the BPM for a desired song. It simply rescales the clip speed to match the desired BPM. Useful for assembling practice videos.

(not built yet)

# Setup
Requirements:
- Python 3.11 or higher

## Steps - Typical Python Install
1. Download the files from the repository;
2. Create a [virtual environment](https://docs.python.org/3/library/venv.html) and activate it;
3. Install the repo as a package with `pip install -e .` in the root directory of the repo;
4. Run the tools from the command line using `light-eater`, `rapid-crow`, `tthk`, or `muramasa`.

If you are on Linux or WSL, you can make these commands accessible from anywhere by adding the virtual environment's `bin` directory to your PATH.

## Alternative Steps with `uv`
I highly recommend using [`uv`](https://github.com/astral-sh/uv) to expedite this process.

Simply run
```
uv tool install git+https://github.com/itchono/wota-tools.git
```

The commands `light-eater`, `rapid-crow`, `tthk`, and `muramasa` will be available in your shell after installation.
