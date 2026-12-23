import numpy as np
import numpy.typing as npt
from PIL import Image


def mean(img_array: npt.NDArray[np.uint8]) -> Image.Image:
    """
    Compute the mean of a list of images.
    """
    # ensure input dtype is uint8
    if img_array.dtype != np.uint8:
        raise ValueError("Input image array must be of type uint8.")

    # Compute the mean along the first axis (the image axis)
    mean_array = np.mean(img_array.astype(np.float32), axis=0).astype(np.uint8)

    # Convert the mean array back to an image
    return Image.fromarray(mean_array)


def maximum(img_array: npt.NDArray[np.uint8]) -> Image.Image:
    """
    Compute the maximum of a list of images.

    Useful for light trail effect, where you want to keep the brightest pixels
    from each frame.
    """
    # ensure input dtype is uint8
    if img_array.dtype != np.uint8:
        raise ValueError("Input image array must be of type uint8.")

    # Compute the maximum along the first axis (the image axis)
    max_array = np.max(img_array, axis=0)

    # Convert the max array back to an image
    return Image.fromarray(max_array)
