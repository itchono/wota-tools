def parse_timestamp(ts: str) -> tuple[int, int]:
    """
    Parse a timestamp string and return the total number of seconds plus a frame
    offset.

    Parsing works like ffmpeg, which accepts timestamps in the following
    formats:
    - "HH:MM:SS"
    - "MM:SS"
    - "SS"

    plus the notation "HH:MM:SS+FF" where FF is the number of frames, which will
    be converted to seconds based on the frame rate. we also allow for a
    negative sign in front of the frame offset, e.g. "HH:MM:SS-FF".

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
