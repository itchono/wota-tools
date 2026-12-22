from argparse import ArgumentParser
from fractions import Fraction
from math import isfinite

import av
import numpy as np
from matplotlib import pyplot as plt
from scipy import fft, signal


def extract_mono_audio(file_path: str, target_sr: int = 16000) -> np.ndarray:
    """Extracts and resamples the first audio stream to a 1D float32 NumPy array."""
    resampler = av.AudioResampler(format="fltp", layout="mono", rate=target_sr)
    chunks = []

    with av.open(file_path) as container:
        stream = container.streams.audio[0]
        for frame in container.decode(stream):
            for resampled_frame in resampler.resample(frame):
                chunks.append(resampled_frame.to_ndarray()[0])

        # Flush remaining samples from the resampler buffer
        for resampled_frame in resampler.resample(None):
            chunks.append(resampled_frame.to_ndarray()[0])

    return np.concatenate(chunks) if chunks else np.array([], dtype=np.float32)


def export_mono_audio(audio: np.ndarray, sr: int, output_path: str) -> None:
    """Exports a 1D float32 NumPy array as a mono WAV file."""
    import soundfile as sf

    sf.write(output_path, audio, sr, subtype="PCM_16")


def gcc_phat_offset(
    ref: np.ndarray, target: np.ndarray, sr: int, max_shift_sec: float = None
) -> float:
    """Finds the time offset (in seconds) of target relative to ref using GCC-PHAT."""
    sos = signal.butter(
        4, [300, 3400], btype="bandpass", fs=sr, output="sos"
    )  # bandpass filter to remove HF and LF noise
    ref_filt = signal.sosfilt(sos, ref)
    target_filt = signal.sosfilt(sos, target)

    # Pad to next power of 2 for fast linear FFT cross-correlation
    n = ref_filt.shape[0] + target_filt.shape[0]
    n_fft = fft.next_fast_len(n)

    SIG = fft.rfft(ref_filt, n=n_fft)
    REFSIG = fft.rfft(target_filt, n=n_fft)

    # Cross-power spectrum normalized by magnitude (Phase Transform)
    R = SIG * np.conj(REFSIG)
    cc = fft.irfft(R / (np.abs(R) + 1e-12), n=n_fft)

    max_shift = int(n_fft // 2)
    if max_shift_sec is not None:
        max_shift = min(int(sr * max_shift_sec), max_shift)

    # Rearrange zero-lag to the center
    cc = np.concatenate((cc[-max_shift:], cc[: max_shift + 1]))
    shift_samples = np.argmax(np.abs(cc)) - max_shift

    return shift_samples / float(sr)


def redub_video_with_audio(
    video_path: str,
    audio_path: str,
    output_path: str,
    audio_delay_sec: float,
) -> None:
    """Replace a video's audio; positive delays it and negative trims its start."""
    if not isfinite(audio_delay_sec):
        raise ValueError("audio_delay_sec must be a finite number.")

    delay = Fraction(str(audio_delay_sec))

    with (
        av.open(video_path) as video,
        av.open(audio_path) as audio,
        av.open(output_path, mode="w") as output,
    ):
        video_stream = video.streams.video[0]
        audio_stream = audio.streams.audio[0]
        output_video_stream = output.add_stream_from_template(video_stream)
        is_webm = "webm" in output.format.name
        audio_rate = 48000 if is_webm else audio_stream.rate or 48000
        audio_layout = audio_stream.layout.name if audio_stream.layout else "stereo"
        audio_layout = {"1 channels": "mono", "2 channels": "stereo"}.get(
            audio_layout, audio_layout
        )
        audio_codec = "libopus" if is_webm else "aac"
        output_audio_stream = output.add_stream(audio_codec, rate=audio_rate)
        output_audio_stream.layout = audio_layout
        audio_resampler = av.AudioResampler(
            format=output_audio_stream.format.name,
            layout=output_audio_stream.layout.name,
            rate=audio_rate,
        )
        delay_samples = round(delay * audio_rate)
        audio_samples_to_skip = max(0, -delay_samples)
        audio_pts = max(0, delay_samples)

        for packet in video.demux(video_stream):
            if packet.pts is None and packet.dts is None:
                continue
            packet.stream = output_video_stream
            output.mux(packet)

        def encode_audio_frame(frame: av.AudioFrame) -> None:
            nonlocal audio_pts, audio_samples_to_skip
            if audio_samples_to_skip:
                samples_to_skip = min(audio_samples_to_skip, frame.samples)
                audio_samples_to_skip -= samples_to_skip
                if samples_to_skip == frame.samples:
                    return

                frame_samples = frame.to_ndarray()
                if not frame.format.is_planar:
                    samples_to_skip *= len(frame.layout.channels)
                frame = av.AudioFrame.from_ndarray(
                    np.ascontiguousarray(frame_samples[:, samples_to_skip:]),
                    format=frame.format.name,
                    layout=frame.layout.name,
                )
                frame.sample_rate = audio_rate

            frame.pts = audio_pts
            frame.time_base = Fraction(1, audio_rate)
            audio_pts += frame.samples
            for packet in output_audio_stream.encode(frame):
                output.mux(packet)

        for frame in audio.decode(audio_stream):
            for resampled_frame in audio_resampler.resample(frame):
                encode_audio_frame(resampled_frame)
        for resampled_frame in audio_resampler.resample(None):
            encode_audio_frame(resampled_frame)
        for packet in output_audio_stream.encode():
            output.mux(packet)


def main() -> None:
    parser = ArgumentParser(
        description="Time Traveler: Redub a video with a new audio track."
    )
    parser.add_argument("video_path", type=str, help="Path to the input video file.")
    parser.add_argument("audio_path", type=str, help="Path to the input audio file.")
    parser.add_argument("output_path", type=str, help="Path to the output video file.")
    args = parser.parse_args()

    # --- Example Usage ---
    SAMPLE_RATE = 16000
    ref_audio = extract_mono_audio(args.video_path, target_sr=SAMPLE_RATE)
    target_audio = extract_mono_audio(args.audio_path, target_sr=SAMPLE_RATE)

    # Set max_shift_sec if you know the recordings started within e.g. 30 seconds of each other
    offset = gcc_phat_offset(
        ref_audio, target_audio, sr=SAMPLE_RATE, max_shift_sec=60.0
    )

    print(f"Target offset: {offset:.4f} seconds")
    if offset > 0:
        print(
            f"-> Target started {offset:.4f}s AFTER reference (pad target start with silence)."
        )
    else:
        print(
            f"-> Target started {abs(offset):.4f}s BEFORE reference (trim {abs(offset):.4f}s from target)."
        )
    redub_video_with_audio(args.video_path, args.audio_path, args.output_path, offset)
