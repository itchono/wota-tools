import numpy as np
from PIL import Image


def mean(img_array: np.ndarray) -> Image.Image:
    """
    Compute the mean of a list of images.

    Used to get long exposure effect.
    """
    # Compute the mean along the first axis (the image axis)
    mean_array = np.mean(img_array, axis=0).astype(np.uint8)

    # Convert the mean array back to an image
    return Image.fromarray(mean_array)


def maximum(img_array: np.ndarray) -> Image.Image:
    """
    Compute the maximum of a list of images.

    Useful for light trail effect, where you want to keep the brightest pixels from each frame.
    """

    # Compute the maximum along the first axis (the image axis)
    max_array = np.max(img_array, axis=0).astype(np.uint8)

    # Convert the max array back to an image
    return Image.fromarray(max_array)


def median(img_array: np.ndarray) -> Image.Image:
    """
    Compute the median of a list of images.

    Useful for reducing noise in a sequence of images.
    """

    # Compute the median along the first axis (the image axis)
    median_array = np.median(img_array.astype(np.uint8), axis=0).astype(np.uint8)

    # Convert the median array back to an image
    return Image.fromarray(median_array)
