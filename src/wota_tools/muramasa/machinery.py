from collections.abc import Iterable, Iterator
from contextlib import ExitStack
from fractions import Fraction
from math import isfinite
from pathlib import Path
from tempfile import TemporaryDirectory

import av
import numpy as np
from tqdm import tqdm

from .. import logger

PRESETS = {
    "360p": 360,
    "480p": 480,
    "720p": 720,
    "1080p": 1080,
    "1440p": 1440,
    "4k": 2160,
}


def calculate_bitrate(
    target_size_mb: float, duration: float, audio_kbps: int
) -> int:
    if not isfinite(target_size_mb) or target_size_mb <= 0:
        raise ValueError("Target size must be a positive finite number.")
    if not isfinite(duration) or duration <= 0:
        raise ValueError("Video duration must be a positive finite number.")
    if audio_kbps < 0:
        raise ValueError("Audio bitrate cannot be negative.")

    total_bits = target_size_mb * 8 * 1024 * 1024
    total_kbps = total_bits / duration / 1000
    video_kbps = total_kbps - audio_kbps

    if video_kbps < 200:
        raise ValueError("Target size too small (bitrate too low).")

    return int(video_kbps)


def _stream_start(stream: av.stream.Stream) -> Fraction:
    if stream.start_time is not None and stream.time_base is not None:
        return stream.start_time * stream.time_base
    return Fraction(0)


def _video_duration(
    container: av.container.InputContainer, stream: av.video.stream.VideoStream
) -> Fraction:
    if container.duration is not None:
        duration = Fraction(container.duration, av.time_base)
        if duration > 0:
            return duration
    if stream.duration is not None and stream.time_base is not None:
        duration = stream.duration * stream.time_base
        if duration > 0:
            return duration
    raise ValueError("Could not determine the input video's duration.")


def _output_size(
    width: int, height: int, target_height: int
) -> tuple[int, int]:
    output_width = max(2, round(width * target_height / height / 2) * 2)
    return output_width, target_height


def _configured_video_context(
    context: av.codec.context.CodecContext,
    width: int,
    height: int,
    fps: int,
    bitrate_kbps: int,
    pass_number: int,
    stats_prefix: str,
) -> None:
    context.width = width
    context.height = height
    context.pix_fmt = "yuv420p"
    context.framerate = Fraction(fps, 1)
    context.time_base = Fraction(1, fps)
    context.bit_rate = bitrate_kbps * 1000
    context.options["flags"] = f"+pass{pass_number}"
    context.options["stats"] = stats_prefix
    context.options["preset"] = "fast"


def _filtered_video_frames(
    frames: Iterable[av.VideoFrame],
    stream: av.video.stream.VideoStream,
    width: int,
    height: int,
    fps: int,
) -> Iterator[av.VideoFrame]:
    graph = av.filter.Graph()
    source = graph.add_buffer(template=stream)
    setpts = graph.add("setpts", args="PTS-STARTPTS")
    fps_filter = graph.add("fps", args=str(fps))
    scale = graph.add("scale", args=f"{width}:{height}")
    pixel_format = graph.add("format", args="pix_fmts=yuv420p")
    sink = graph.add("buffersink")
    source.link_to(setpts)
    setpts.link_to(fps_filter)
    fps_filter.link_to(scale)
    scale.link_to(pixel_format)
    pixel_format.link_to(sink)
    graph.configure()

    def pull_filtered_frames() -> Iterator[av.VideoFrame]:
        while True:
            try:
                yield graph.pull()
            except (av.error.BlockingIOError, EOFError):
                return

    for frame in frames:
        graph.push(frame)
        yield from pull_filtered_frames()

    graph.push(None)
    yield from pull_filtered_frames()


def resize_video(
    input_path: str | Path,
    output_path: str | Path,
    size: float = 10.0,
    preset: str = "720p",
    fps: int = 30,
    audio_bitrate: int = 128,
) -> None:
    input_file = Path(input_path)
    output_file = Path(output_path)
    if input_file.resolve() == output_file.resolve():
        raise ValueError("Input and output paths must be different.")
    if preset not in PRESETS:
        raise ValueError(f"Unknown resolution preset: {preset}")
    if fps <= 0:
        raise ValueError("FPS must be a positive integer.")
    if audio_bitrate <= 0:
        raise ValueError("Audio bitrate must be a positive integer.")

    with av.open(str(input_file)) as source:
        video_stream = source.streams.video[0]
        duration = _video_duration(source, video_stream)
        video_start = _stream_start(video_stream)
        output_width, output_height = _output_size(
            video_stream.width, video_stream.height, PRESETS[preset]
        )
        has_audio = bool(source.streams.audio)
        video_kbps = calculate_bitrate(
            size, float(duration), audio_bitrate if has_audio else 0
        )

    logger.info(
        "Targeting a video at %s, %d kbps",
        preset,
        video_kbps,
    )

    with TemporaryDirectory(prefix="muramasa-") as temp_dir:
        stats_prefix = str(Path(temp_dir) / "twopass")
        with av.open(str(input_file)) as source:
            input_video_stream = source.streams.video[0]
            context = av.CodecContext.create("libx264", "w")
            _configured_video_context(
                context,
                output_width,
                output_height,
                fps,
                video_kbps,
                1,
                stats_prefix,
            )
            context.open()
            for frame in _filtered_video_frames(
                tqdm(
                    source.decode(input_video_stream),
                    total=input_video_stream.frames or None,
                    desc="Pass 1/2",
                    unit="frame",
                ),
                input_video_stream,
                output_width,
                output_height,
                fps,
            ):
                context.encode(frame)
            context.encode(None)
            del context

        with ExitStack() as stack:
            video_source = stack.enter_context(av.open(str(input_file)))
            output = stack.enter_context(av.open(str(output_file), mode="w"))
            input_video_stream = video_source.streams.video[0]
            output_video_stream = output.add_stream("libx264", rate=fps)
            output_video_stream.width = output_width
            output_video_stream.height = output_height
            output_video_stream.pix_fmt = "yuv420p"
            output_video_stream.bit_rate = video_kbps * 1000
            _configured_video_context(
                output_video_stream.codec_context,
                output_width,
                output_height,
                fps,
                video_kbps,
                2,
                stats_prefix,
            )

            audio_source = (
                stack.enter_context(av.open(str(input_file)))
                if has_audio
                else None
            )
            input_audio_stream = (
                audio_source.streams.audio[0]
                if audio_source is not None
                else None
            )
            output_audio_stream = None
            resampler = None
            audio_rate = 0
            audio_layout = ""
            audio_pts = 0
            max_audio_samples = 0
            if input_audio_stream is not None:
                audio_rate = input_audio_stream.rate or 48000
                audio_layout = (
                    input_audio_stream.layout.name
                    if input_audio_stream.layout
                    else "stereo"
                )
                output_audio_stream = output.add_stream("aac", rate=audio_rate)
                output_audio_stream.layout = audio_layout
                output_audio_stream.bit_rate = audio_bitrate * 1000
                resampler = av.AudioResampler(
                    format="fltp",
                    layout=audio_layout,
                    rate=audio_rate,
                )
                audio_start = _stream_start(input_audio_stream)
                audio_pts = round((audio_start - video_start) * audio_rate)
                max_audio_samples = round(duration * audio_rate)

            for frame in _filtered_video_frames(
                tqdm(
                    video_source.decode(input_video_stream),
                    total=input_video_stream.frames or None,
                    desc="Pass 2/2",
                    unit="frame",
                ),
                input_video_stream,
                output_width,
                output_height,
                fps,
            ):
                for packet in output_video_stream.encode(frame):
                    output.mux(packet)
            for packet in output_video_stream.encode(None):
                output.mux(packet)

            if (
                audio_source is not None
                and input_audio_stream is not None
                and output_audio_stream is not None
                and resampler is not None
            ):

                def encode_audio_frame(frame: av.AudioFrame) -> None:
                    nonlocal audio_pts
                    samples_to_skip = max(0, -audio_pts)
                    samples_to_encode = min(
                        frame.samples - samples_to_skip,
                        max_audio_samples - audio_pts - samples_to_skip,
                    )
                    if samples_to_encode <= 0:
                        audio_pts += frame.samples
                        return
                    if samples_to_skip or samples_to_encode < frame.samples:
                        samples = frame.to_ndarray()
                        frame = av.AudioFrame.from_ndarray(
                            np.ascontiguousarray(
                                samples[
                                    :,
                                    samples_to_skip : samples_to_skip
                                    + samples_to_encode,
                                ]
                            ),
                            format=frame.format.name,
                            layout=frame.layout.name,
                        )
                        frame.sample_rate = audio_rate
                    frame.pts = max(0, audio_pts + samples_to_skip)
                    frame.time_base = Fraction(1, audio_rate)
                    audio_pts += samples_to_encode + samples_to_skip
                    for packet in output_audio_stream.encode(frame):
                        output.mux(packet)

                for frame in tqdm(
                    audio_source.decode(input_audio_stream),
                    desc="Audio",
                    unit="frame",
                ):
                    for resampled_frame in resampler.resample(frame):
                        encode_audio_frame(resampled_frame)
                for resampled_frame in resampler.resample(None):
                    encode_audio_frame(resampled_frame)
                for packet in output_audio_stream.encode(None):
                    output.mux(packet)

    final_size_mb = output_file.stat().st_size / (1024 * 1024)
    logger.info("Finished; output size: %.2f MB", final_size_mb)
