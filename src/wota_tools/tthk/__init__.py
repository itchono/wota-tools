from argparse import ArgumentParser

from .ingest import extract_mono_audio
from .output import redub_video_with_audio
from .process import gcc_phat_offset, interpret_offset


def main() -> None:
    parser = ArgumentParser(
        description="Time Traveler: Redub a video with a new audio track."
    )
    parser.add_argument(
        "video_path", type=str, help="Path to the input video file."
    )
    parser.add_argument(
        "audio_path", type=str, help="Path to the input audio file."
    )
    parser.add_argument(
        "output_path", type=str, help="Path to the output video file."
    )
    parser.add_argument(
        "--manual",
        action="store_true",
        help="Enable manual offset selection via a plot of the cross-correlation"
        " function. Use this if you have trouble with automatic detection.",
    )
    parser.add_argument(
        "--sr",
        type=int,
        metavar="SAMPLE_RATE",
        default=16000,
        help="Sample rate for audio processing. Defaults to 16000 Hz.",
    )
    parser.add_argument(
        "--bandpass",
        type=int,
        nargs=2,
        default=(300, 7000),
        metavar=("LOWER_Hz", "UPPER_Hz"),
        help="Frequency range for bandpass filtering (in Hz) to remove "
        "high-frequency and low-frequency noise. "
        "Defaults to 300-7000 Hz. Set to 0 0 to disable bandpass filtering."
        " Retain lower bound for bassline, retain "
        "upper bound for higher pitch vocals.",
    )
    args = parser.parse_args()

    sr = args.sr
    ref_audio = extract_mono_audio(args.video_path, target_sr=sr)
    target_audio = extract_mono_audio(args.audio_path, target_sr=sr)

    offset = gcc_phat_offset(
        ref_audio,
        target_audio,
        sr=sr,
        bandpass=tuple(args.bandpass)
        if tuple(args.bandpass) != (0, 0)
        else (None, None),
        manual=args.manual,
    )

    print(f"Target offset: {offset:.4f} seconds")
    print(interpret_offset(offset))

    redub_video_with_audio(
        args.video_path, args.audio_path, args.output_path, offset
    )
    print(f"Redubbed video saved to {args.output_path}")
