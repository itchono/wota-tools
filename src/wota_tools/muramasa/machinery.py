#!/usr/bin/env -S uv run --script

import argparse
import json
import os
import subprocess
import sys

# Resolution presets (height-based)
PRESETS = {
    "360p": 360,
    "480p": 480,
    "720p": 720,
    "1080p": 1080,
    "1440p": 1440,
    "4k": 2160,
}


def run_cmd(cmd):
    print("Running:", " ".join(cmd))
    result = subprocess.run(cmd)

    if result.returncode != 0:
        sys.exit("FFmpeg command failed.")


def get_video_duration(filename):
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "json",
        filename,
    ]

    result = subprocess.run(cmd, capture_output=True, text=True, check=True)

    data = json.loads(result.stdout)
    return float(data["format"]["duration"])


def calculate_bitrate(target_size_mb, duration, audio_kbps):
    total_bits = target_size_mb * 8 * 1024 * 1024
    total_kbps = total_bits / duration / 1000
    video_kbps = total_kbps - audio_kbps

    if video_kbps < 200:
        raise ValueError("Target size too small (bitrate too low).")

    return int(video_kbps)


def build_vf_filter(preset, fps):
    filters = []

    # Frame rate conversion
    if fps:
        filters.append(f"fps={fps}")

    # Scaling
    if preset in PRESETS:
        h = PRESETS[preset]
        filters.append(f"scale=-2:{h}")

    if not filters:
        return None

    return ",".join(filters)


def main():
    parser = argparse.ArgumentParser(
        description="Resize video to target size (2-pass, FPS normalize)"
    )

    parser.add_argument("input")
    parser.add_argument("output")

    parser.add_argument(
        "--size", type=float, default=10.0, help="Target size in MB"
    )

    parser.add_argument(
        "--preset",
        choices=PRESETS.keys(),
        default="720p",
        help="Resolution preset (default: 720p)",
    )

    parser.add_argument(
        "--fps", type=int, default=30, help="Target frame rate (default: 30)"
    )

    parser.add_argument(
        "--audio-bitrate", type=int, default=128, help="Audio bitrate in kbps"
    )

    parser.add_argument(
        "--codec", default="libx264", help="Video codec (default: libx264)"
    )

    args = parser.parse_args()

    if not os.path.exists(args.input):
        sys.exit("Input file not found.")

    print("Reading duration...")
    duration = get_video_duration(args.input)

    print(f"Duration: {duration:.2f}s")

    video_kbps = calculate_bitrate(args.size, duration, args.audio_bitrate)

    print(f"Video bitrate: {video_kbps} kbps")

    vf = build_vf_filter(args.preset, args.fps)

    vf_args = []
    if vf:
        vf_args = ["-vf", vf]
        print(f"Filters: {vf}")

    passlog = "ffmpeg2pass"

    # ---------------- First Pass ----------------

    cmd1 = [
        "ffmpeg",
        "-y",
        "-i",
        args.input,
        "-c:v",
        args.codec,
        "-b:v",
        f"{video_kbps}k",
        "-pass",
        "1",
        "-passlogfile",
        passlog,
        "-an",
        "-f",
        "mp4",
        os.devnull,
    ]

    if vf_args:
        cmd1[4:4] = vf_args

    print("\n--- Pass 1 ---")
    run_cmd(cmd1)

    # ---------------- Second Pass ----------------

    cmd2 = [
        "ffmpeg",
        "-y",
        "-i",
        args.input,
        "-c:v",
        args.codec,
        "-b:v",
        f"{video_kbps}k",
        "-pass",
        "2",
        "-passlogfile",
        passlog,
        "-c:a",
        "aac",
        "-b:a",
        f"{args.audio_bitrate}k",
        args.output,
    ]

    if vf_args:
        cmd2[4:4] = vf_args

    print("\n--- Pass 2 ---")
    run_cmd(cmd2)

    # Cleanup
    for f in [passlog + "-0.log", passlog + "-0.log.mbtree"]:
        if os.path.exists(f):
            os.remove(f)

    print("\nDone.")

    if os.path.exists(args.output):
        size = os.path.getsize(args.output) / (1024 * 1024)
        print(f"Final size: {size:.2f} MB")


if __name__ == "__main__":
    main()
