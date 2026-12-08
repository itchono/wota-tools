from argparse import ArgumentParser

from .aggregate import maximum
from .ingest import video_to_frames


def main() -> None:
    parser = ArgumentParser(
        description="Process a video to create a light eater effect."
    )
    parser.add_argument("video_path", type=str, help="Path to the input video file.")
    parser.add_argument(
        "start_ts",
        type=str,
        help="Start timestamp in the format 'HH:MM:SS+FF' (+/- FF frame offset).",
    )
    parser.add_argument(
        "end_ts",
        type=str,
        help="End timestamp in the format 'HH:MM:SS+FF' (+/- FF frame offset).",
    )
    parser.add_argument(
        "--output",
        type=str,
        default="output.jpg",
        help="Output image file name (default: output.jpg).",
    )

    args = parser.parse_args()

    # Extract frames from the video
    frames = video_to_frames(args.video_path, args.start_ts, args.end_ts)

    result_image = maximum(frames)

    # Save the resulting image
    result_image.save(args.output)
    print(f"Processed image saved as {args.output}")
