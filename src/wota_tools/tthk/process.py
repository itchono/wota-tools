import numpy as np
from matplotlib import pyplot as plt
from scipy import fft, signal

from .. import logger


def manual_offset_widget(cc: np.ndarray, sr: int):
    """
    Manual method of producing audio offset
    from cross-correlation function. Displays a plot of the cross-correlation
    function and allows the user to click on the plot to select the offset.

    Sets the automatic offset by default.
    """
    # infer max_shift from cc length
    max_shift = (len(cc) - 1) // 2

    cc_abs = np.abs(cc)
    curr_best = np.argmax(cc_abs) - max_shift

    shift_idx = np.arange(-max_shift, max_shift + 1)

    plt.plot(shift_idx, cc_abs, label="Cross-correlation")
    plt.title("Click to select the offset manually (close window to confirm)")
    (marker,) = plt.plot(
        curr_best,
        cc_abs[curr_best + max_shift],
        "ro",
        label=f"Selection: {curr_best / sr:.4f}s",
    )
    plt.gca().xaxis.set_major_formatter(
        plt.FuncFormatter(lambda x, _: f"{x / sr:.2f}s")
    )  # scale x-axis to seconds
    plt.legend()

    snap_window = int(3 * sr)  # 3 seconds window for snapping

    def on_click(event):
        nonlocal curr_best
        if event.inaxes:
            click_idx = event.xdata + max_shift

            # find maximum within +/- snap_window of click_idx
            start_idx = int(max(0, click_idx - snap_window))
            end_idx = int(min(len(cc_abs), click_idx + snap_window))
            new_idx = np.argmax(cc_abs[start_idx:end_idx]) + start_idx

            curr_best = new_idx - max_shift

            # update the marker position
            marker.set_xdata((new_idx - max_shift,))
            marker.set_ydata((cc_abs[new_idx],))
            marker.set_label(f"Selection: {curr_best / sr:.4f}s")
            plt.legend()
            plt.draw()

    # register the click event
    plt.gcf().canvas.mpl_connect("button_press_event", on_click)
    plt.show()

    return curr_best  # return the selected offset in samples


def gcc_phat_offset(
    ref: np.ndarray,
    target: np.ndarray,
    sr: int,
    *,
    bandpass: tuple[float, float] = (300, 7000),
    manual: bool = False,
) -> float:
    """
    Finds the time in seconds by which the target signal must be shifted
    to best align with the reference signal using the Generalized
    Cross-Correlation with Phase Transform (GCC-PHAT) method.

    A negative offset indicates that we must trim the start of the target
    signal, while a positive offset indicates that we must pad the start of
    the target signal with silence.

    Parameters
    ----------
    ref : np.ndarray
        The reference audio signal (1D float32 array).
    target : np.ndarray
        The target audio signal (1D float32 array).
    sr : int
        The sample rate of the audio signals.
    bandpass : tuple[float, float], optional
        The frequency range for the bandpass filter to remove high-frequency
        and low-frequency noise. Defaults to (300, 7000) Hz.
        Set to (None, None) to disable bandpass filtering.
    manual : bool, optional
        If True, will plot the cross-correlation function for manual inspection
        and re-selection.

    Returns
    -------
    float
        The time offset (in seconds) of the target signal relative to the
        reference signal.

    """
    if bandpass != (None, None):
        sos = signal.butter(
            4, bandpass, btype="bandpass", fs=sr, output="sos"
        )  # bandpass filter to remove HF and LF noise
        ref_filt = signal.sosfilt(sos, ref)
        target_filt = signal.sosfilt(sos, target)
    else:
        ref_filt = ref
        target_filt = target

    logger.info(
        f"Reference signal length: {len(ref_filt)} samples, "
        f"Target signal length: {len(target_filt)} samples."
    )

    # Pad to next power of 2 for fast linear FFT cross-correlation
    n = 2 * max(len(ref_filt), len(target_filt))

    n_fft = fft.next_fast_len(n)
    logger.info(f"Using FFT length of {n_fft} for cross-correlation.")

    SIG = fft.rfft(ref_filt, n=n_fft)
    REFSIG = fft.rfft(target_filt, n=n_fft)

    # Cross-power spectrum normalized by magnitude (Phase Transform)
    R = SIG * np.conj(REFSIG)
    cc = fft.irfft(R / (np.abs(R) + 1e-12), n=n_fft)

    # shift the cross-correlation to center the zero-lag
    max_shift = int(n_fft // 2)

    # Rearrange zero-lag to the center
    cc = np.concatenate((cc[-max_shift:], cc[: max_shift + 1]))

    if manual:
        shift_samples = manual_offset_widget(cc, sr)
    else:
        shift_samples = np.argmax(np.abs(cc)) - max_shift

    return shift_samples / float(sr)


def interpret_offset(offset: float) -> str:
    """
    Interpret the offset in seconds and return a human-readable string.
    """
    if offset > 0:
        return (
            f"Target started {offset:.4f}s AFTER reference"
            " (pad target start with silence)."
        )
    elif offset < 0:
        return (
            f"Target started {abs(offset):.4f}s BEFORE reference"
            f" (trim {abs(offset):.4f}s from target)."
        )
    else:
        return "Target and reference are perfectly aligned."
