from pathlib import Path

import av
import numpy as np
import numpy.typing as npt
from tqdm import tqdm

from wota_tools.lib import parse_timestamp

from .. import logger


def video_to_frames(
    video_path: Path, start_ts: str, end_ts: str
) -> npt.NDArray[np.uint8]:
    """
    Extract frames from a video file between the specified timestamps.

    Args:
        video_path (Path): Path to the video file.
        start_ts (str): Start timestamp in the format "HH:MM:SS".
        end_ts (str): End timestamp in the format "HH:MM:SS".

    Returns:
        np.ndarray: Array of extracted frames as numpy arrays of shape
        (num_frames, height, width, channels).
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

        # estimate total number of frames to process based on duration and fps
        estimated_total_frames = int(
            np.ceil((end_seconds - start_seconds) * fps)
        )

        pbar = tqdm(total=estimated_total_frames, desc="Extracting frames")

        frames = []

        for frame in container.decode(stream):
            if frame.pts is None:
                logger.warning("Frame has no PTS. Skipping frame.")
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
