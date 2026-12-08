from pathlib import Path
from warnings import warn

import av
import numpy as np
from tqdm import tqdm


def parse_timestamp(ts: str) -> tuple[int, int]:
    """
    Parse a timestamp string and return the total number of seconds plus a frame offset.

    Parsing works like ffmpeg, which accepts timestamps in the following formats:
    - "HH:MM:SS"
    - "MM:SS"
    - "SS"

    plus the notation "HH:MM:SS+FF" where FF is the number of frames, which will be converted to seconds based on the frame rate.
    we also allow for a negative sign in front of the frame offset, e.g. "HH:MM:SS-FF".

    Args:
        ts (str): Timestamp string

    Returns:
        int: Total number of seconds.
        int: Frame offset (if any), otherwise 0.
    """
    if "+" in ts:
        time_part, frame_part = ts.split("+")
        frame_offset = int(frame_part)
    elif "-" in ts:
        time_part, frame_part = ts.split("-")
        frame_offset = -int(frame_part)
    else:
        time_part = ts
        frame_offset = 0

    parts = list(map(int, time_part.split(":")))
    if len(parts) == 3:
        hours, minutes, seconds = parts
    elif len(parts) == 2:
        hours = 0
        minutes, seconds = parts
    elif len(parts) == 1:
        hours = 0
        minutes = 0
        seconds = parts[0]
    else:
        raise ValueError(f"Invalid timestamp format: {ts}")

    total_seconds = hours * 3600 + minutes * 60 + seconds
    return total_seconds, frame_offset


def video_to_frames(video_path: Path, start_ts: str, end_ts: str) -> np.ndarray:
    """
    Extract frames from a video file between the specified timestamps.

    Args:
        video_path (Path): Path to the video file.
        start_ts (str): Start timestamp in the format "HH:MM:SS".
        end_ts (str): End timestamp in the format "HH:MM:SS".

    Returns:
        np.ndarray: Array of extracted frames as numpy arrays of shape (num_frames, height, width, channels).
    """

    # seek to the start timestamp
    start_seconds, start_frame_offset = parse_timestamp(start_ts)
    end_seconds, end_frame_offset = parse_timestamp(end_ts)

    with av.open(video_path) as container:
        stream = container.streams.video[0]

        fps = stream.average_rate
        timebase = stream.time_base

        start_seconds += start_frame_offset / fps
        end_seconds += end_frame_offset / fps

        # convert to pts
        start_pts = int(start_seconds / timebase)
        end_pts = int(end_seconds / timebase)

        # seek to the nearest keyframe before the start timestamp
        container.seek(start_pts, any_frame=False, backward=True, stream=stream)

        # estimate total number of frames to process based on the duration and fps
        estimated_total_frames = int(np.ceil((end_seconds - start_seconds) * fps))

        pbar = tqdm(total=estimated_total_frames, desc="Extracting frames")

        frames = []

        for frame in container.decode(stream):
            if frame.pts is None:
                warn("Frame has no presentation timestamp (PTS). Skipping frame.")
                continue  # Skip frames without a valid presentation timestamp

            if frame.pts < start_pts:
                continue  # Skip frames before the start timestamp
            if frame.pts > end_pts:
                break  # Stop processing after the end timestamp

            # Convert the frame to a numpy array and append to the list
            img = frame.to_ndarray(format="rgb24")
            frames.append(img)
            pbar.update(1)

    return np.array(frames)
