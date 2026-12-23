from argparse import ArgumentParser

from .machinery import PRESETS, resize_video


def main() -> None:
    parser = ArgumentParser(
        description="Resize and re-encode a video to a target file size."
    )
    parser.add_argument("input", help="Path to the input video.")
    parser.add_argument("output", help="Path to the output video.")
    parser.add_argument(
        "--size",
        type=float,
        default=10.0,
        help="Target size in MB (default: 10).",
    )
    parser.add_argument(
        "--preset",
        choices=PRESETS,
        default="720p",
        help="Output resolution (default: 720p).",
    )
    parser.add_argument(
        "--fps",
        type=int,
        default=30,
        help="Output frame rate (default: 30).",
    )
    parser.add_argument(
        "--audio-bitrate",
        type=int,
        default=128,
        help="Audio bitrate in kbps (default: 128).",
    )
    args = parser.parse_args()
    resize_video(
        args.input,
        args.output,
        size=args.size,
        preset=args.preset,
        fps=args.fps,
        audio_bitrate=args.audio_bitrate,
    )