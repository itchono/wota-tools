import av
import numpy as np
from tqdm import tqdm


def extract_mono_audio(file_path: str, target_sr: int) -> np.ndarray:
    """
    Extracts and resamples the first audio stream in a media file
    to a 1D float32 NumPy array. Accepts any media file format supported by
    PyAV (e.g., MP4, MKV, AVI, etc.).
    """
    resampler = av.AudioResampler(format="fltp", layout="mono", rate=target_sr)
    chunks = []

    with av.open(file_path) as container:
        stream = container.streams.audio[0]
        for frame in tqdm(
            container.decode(stream),
            desc=f"Processing audio frames from {file_path}",
            total=stream.frames,
        ):
            for resampled_frame in resampler.resample(frame):
                chunks.append(resampled_frame.to_ndarray()[0])

        # Flush remaining samples from the resampler buffer
        for resampled_frame in resampler.resample(None):
            chunks.append(resampled_frame.to_ndarray()[0])

    return np.concatenate(chunks) if chunks else np.array([], dtype=np.float32)
