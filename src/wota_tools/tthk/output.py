from fractions import Fraction
from math import isfinite

import av
import numpy as np
from tqdm import tqdm

from .. import logger


def select_audio_settings(
    audio_stream: av.audio.stream.AudioStream, output_format: str
) -> tuple[str, int, str]:
    """
    Selects the appropriate audio codec, sample rate, and layout based on the
    input audio stream and output format.

    Parameters
    ----------
    audio_stream : av.audio.stream.AudioStream
        The input audio stream.
    output_format : str
        The desired output format (e.g., "webm", "matroska", etc.).

    Returns
    -------
    tuple[str, int, str]
        A tuple containing the selected audio codec, sample rate, and layout.
    """
    is_webm = "webm" in output_format.lower()
    is_matroska = "matroska" in output_format.lower()

    audio_rate = 48000 if is_webm else audio_stream.rate or 48000
    audio_layout = audio_stream.layout.name if audio_stream.layout else "stereo"
    audio_layout = {"1 channels": "mono", "2 channels": "stereo"}.get(
        audio_layout, audio_layout
    )

    if is_webm:
        audio_codec = "libopus"
    elif is_matroska:
        audio_codec = "pcm_s16le"
    else:
        audio_codec = "aac"

    return audio_codec, audio_rate, audio_layout


def redub_video_with_audio(
    video_path: str,
    audio_path: str,
    output_path: str,
    audio_delay_sec: float,
) -> None:
    """
    Redub a video, capping audio to its duration; negative delays
    trim its start.
    """
    if not isfinite(audio_delay_sec):
        raise ValueError("audio_delay_sec must be a finite number.")

    delay = Fraction(str(audio_delay_sec))
    output_options = (
        {"avoid_negative_ts": "disabled"}
        if output_path.lower().endswith((".mkv", ".webm"))
        else None
    )

    with (
        av.open(video_path) as video,
        av.open(audio_path) as audio,
        av.open(output_path, mode="w", options=output_options) as output,
    ):
        video_stream = video.streams.video[0]
        audio_stream = audio.streams.audio[0]
        output_video_stream = output.add_stream_from_template(video_stream)
        video_duration = None
        if (
            video_stream.duration is not None
            and video_stream.time_base is not None
        ):
            video_duration = (
                Fraction(video_stream.duration) * video_stream.time_base
            )
        video_start = Fraction(0)
        if (
            video_stream.start_time is not None
            and video_stream.time_base is not None
        ):
            video_start = video_stream.start_time * video_stream.time_base
        video_packet_end = None

        audio_codec, audio_rate, audio_layout = select_audio_settings(
            audio_stream, output.format.name
        )
        logger.info(
            "Selected audio settings: codec=%s, rate=%d, layout=%s",
            audio_codec,
            audio_rate,
            audio_layout,
        )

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

        logger.info("Remuxing video stream...")
        for packet in video.demux(video_stream):
            if packet.pts is None and packet.dts is None:
                continue
            packet_timestamp = (
                packet.pts if packet.pts is not None else packet.dts
            )
            packet_time_base = packet.time_base or video_stream.time_base
            if (
                video_duration is None
                and packet_timestamp is not None
                and packet.duration
                and packet_time_base is not None
            ):
                packet_end = (
                    packet_timestamp + packet.duration
                ) * packet_time_base - video_start
                if video_packet_end is None or packet_end > video_packet_end:
                    video_packet_end = packet_end
            packet.stream = output_video_stream
            output.mux(packet)

        if video_duration is None or video_duration <= 0:
            raise ValueError("Could not determine the input video's duration.")
        video_duration_samples = int(video_duration * audio_rate)

        def encode_audio_frame(frame: av.AudioFrame) -> None:
            nonlocal audio_pts, audio_samples_to_skip
            samples_to_skip = min(audio_samples_to_skip, frame.samples)
            audio_samples_to_skip -= samples_to_skip
            samples_to_encode = min(
                frame.samples - samples_to_skip,
                video_duration_samples - audio_pts,
            )
            if samples_to_encode <= 0:
                return
            if samples_to_skip or samples_to_encode < frame.samples:
                frame_samples = frame.to_ndarray()
                samples_per_sample = (
                    1 if frame.format.is_planar else len(frame.layout.channels)
                )
                start = samples_to_skip * samples_per_sample
                end = start + samples_to_encode * samples_per_sample
                frame = av.AudioFrame.from_ndarray(
                    np.ascontiguousarray(frame_samples[:, start:end]),
                    format=frame.format.name,
                    layout=frame.layout.name,
                )
                frame.sample_rate = audio_rate

            frame.pts = audio_pts
            frame.time_base = Fraction(1, audio_rate)
            audio_pts += frame.samples
            for packet in output_audio_stream.encode(frame):
                output.mux(packet)

        logger.info("Remuxing audio stream...")
        if audio_pts < video_duration_samples:
            for frame in audio.decode(audio_stream):
                for resampled_frame in audio_resampler.resample(frame):
                    encode_audio_frame(resampled_frame)
                    if audio_pts >= video_duration_samples:
                        break
                if audio_pts >= video_duration_samples:
                    break
            if audio_pts < video_duration_samples:
                for resampled_frame in audio_resampler.resample(None):
                    encode_audio_frame(resampled_frame)
        for packet in output_audio_stream.encode():
            output.mux(packet)
