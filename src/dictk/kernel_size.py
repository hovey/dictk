"""Choosing the smallest kernel that matches a speckle pattern reliably.

`error_rate_sweep` cuts many kernels at random positions from a search
area at the center of an image, then finds each one in that same search
area by cross correlation. A kernel too small for the speckle pattern
holds too little texture to pick out its own position, so the
correlation peak lands elsewhere. The fraction of kernels whose peak
misses its true position is the kernel's error rate.
`kernel_size_recommend` reads the smallest kernel width whose error
rate falls within a tolerance.

The cross correlation is a plain sum of products. The whole image is
first shifted to zero mean and scaled to unit standard deviation, once,
and no window is normalized on its own. That is the method the
experiment was first run with. Plain cross correlation favors bright
windows, and a small kernel cannot outweigh that preference, so the
error rate rises steeply as the kernel shrinks. A zero-normalized
correlation (ZNCC) would instead find every kernel exactly, since the
search area here is an exact copy of the area the kernel came from. See
[Kernel Size Selection](../../prediction_improvement/kernel_size_selection.html).

Kernel widths are odd, `2 * kernel_margin + 1`, the width
[`dictk.warp`](./warp.html) uses for each `kernel_margin`.
"""

from collections.abc import Sequence
from typing import Final

import numpy as np

# Kernels per correlation batch. Each batch holds this many search-area
# sized arrays at once, so it bounds peak memory.
BATCH_SIZE: Final = 1_000
# Odd kernel widths 3, 5, ..., 49 px, 24 in all. `range` stops before
# its end value, so 51 is not included. Each width is
# `2 * kernel_margin + 1` for kernel_margin 1 through 24.
DEFAULT_KERNEL_WIDTHS: Final = tuple(range(3, 51, 2))
# Relative margin by which a kernel's true position must outscore every
# other position. A binary speckle gives exact score ties at small
# kernels: a 3 px kernel on a 0/255 pattern ties at 296 of 300 positions
# tried. The FFT's rounding error, near 1e-15 of the peak, then picks
# the winner, and that rounding differs between CPUs. Counting a score
# within this margin as a tie, and a tie as a miss, gives the same
# rates on every platform.
TIE_TOLERANCE: Final = 1e-9


def error_rate_sweep(
    *,
    image: np.ndarray,
    kernel_widths: Sequence[int] = DEFAULT_KERNEL_WIDTHS,
    search_width: int = 120,
    search_height: int = 120,
    count: int = 10_000,
    random_seed: int = 42,
) -> np.ndarray:
    """Each kernel width's cross correlation error rate on `image`.

    For each width, cuts `count` square kernels at uniformly random
    positions inside a `search_width` by `search_height` search area at
    the center of `image`. Each kernel is found by plain cross
    correlation over the whole search area. A kernel misses when any
    other position scores at least as high as the position it was cut
    from, within a relative `TIE_TOLERANCE`. A tie is a miss, because
    the correlation cannot tell the two positions apart. See this
    module's docstring for the method and why it is not a ZNCC.

    Args:
        image: The 2D grayscale image to sample, of any numeric type.
            It must be at least `search_width` wide and `search_height`
            tall, and must not be constant.
        kernel_widths: The kernel widths to try, in pixels. Each must be
            odd, at least 3, and no larger than either search
            dimension. Default 3, 5, ..., 49.
        search_width: The search area's width, in pixels. Default `120`.
        search_height: The search area's height, in pixels. Default
            `120`.
        count: The number of kernels per width. Default `10_000`. Must
            be >= 1.
        random_seed: Seeds the kernel positions, so the same arguments
            give the same rates. Default `42`.

    Returns:
        A 1D array of error rates, from 0 for no misses to 1 for all
        misses, in the order of `kernel_widths`.

    Raises:
        ValueError: If `image` is not 2D, is constant, or is smaller
            than the search area, if a kernel width is even, below 3,
            or larger than the search area, or if `count` is less than
            1.
    """
    if image.ndim != 2:
        raise ValueError(f"image must be 2D, got shape {image.shape}")
    height, width = image.shape
    if search_width > width or search_height > height:
        raise ValueError(
            f"search area {search_width}x{search_height} exceeds image {width}x{height}"
        )
    for kernel_width in kernel_widths:
        if kernel_width < 3 or kernel_width % 2 == 0:
            raise ValueError(f"kernel width {kernel_width} must be odd and >= 3")
        if kernel_width > min(search_width, search_height):
            raise ValueError(
                f"kernel width {kernel_width} exceeds search area "
                f"{search_width}x{search_height}"
            )
    if count < 1:
        raise ValueError(f"count {count} must be >= 1")
    pixels = image.astype(np.float64)
    if pixels.std() == 0:
        raise ValueError("image must not be constant")

    pixels = (pixels - pixels.mean()) / pixels.std()
    top = (height - search_height) // 2
    left = (width - search_width) // 2
    area = pixels[top : top + search_height, left : left + search_width]
    area_spectrum = np.fft.rfft2(area)
    rng = np.random.default_rng(random_seed)
    rates = [
        _kernel_width_error_rate(
            area=area,
            area_spectrum=area_spectrum,
            kernel_width=kernel_width,
            count=count,
            rng=rng,
        )
        for kernel_width in kernel_widths
    ]
    return np.array(rates, dtype=np.float64)


def _kernel_width_error_rate(
    *,
    area: np.ndarray,
    area_spectrum: np.ndarray,
    kernel_width: int,
    count: int,
    rng: np.random.Generator,
) -> float:
    """One kernel width's error rate. Every kernel lies inside `area`,
    so a circular correlation the size of `area` equals the linear
    correlation at every shift that keeps the kernel inside."""
    search_height, search_width = area.shape
    span_y = search_height - kernel_width + 1
    span_x = search_width - kernel_width + 1
    rows = rng.integers(0, span_y, size=count)
    columns = rng.integers(0, span_x, size=count)
    misses = 0
    for start in range(0, count, BATCH_SIZE):
        row = rows[start : start + BATCH_SIZE]
        column = columns[start : start + BATCH_SIZE]
        kernels = np.zeros((len(row), search_height, search_width))
        for i, (r, c) in enumerate(zip(row, column)):
            kernels[i, :kernel_width, :kernel_width] = area[
                r : r + kernel_width, c : c + kernel_width
            ]
        surface = np.fft.irfft2(
            area_spectrum * np.conj(np.fft.rfft2(kernels)),
            s=(search_height, search_width),
        )[:, :span_y, :span_x]
        batch = np.arange(len(row))
        true_score = surface[batch, row, column]
        surface[batch, row, column] = -np.inf
        best_other = surface.reshape(len(row), -1).max(axis=1)
        misses += np.count_nonzero(
            best_other >= true_score - TIE_TOLERANCE * np.abs(true_score)
        )
    return misses / count


def kernel_size_recommend(
    *,
    kernel_widths: Sequence[int],
    error_rates: Sequence[float],
    tolerance: float = 0.001,
) -> tuple[int, int]:
    """The smallest kernel whose error rate is within `tolerance`.

    Args:
        kernel_widths: The kernel widths tried, in pixels, as passed to
            `error_rate_sweep`.
        error_rates: Each width's error rate, as `error_rate_sweep`
            returns them, in the same order.
        tolerance: The largest acceptable error rate. Default `0.001`,
            one miss per 1000 kernels. Must be from 0 to 1.

    Returns:
        `(kernel_width, kernel_height)`, both the smallest width whose
        error rate is at most `tolerance`. Each kernel is square. For
        `dictk.warp` or `dictk.grid.locate_warp`, use
        `kernel_margin_width = (kernel_width - 1) // 2`, and the same
        for the height.

    Raises:
        ValueError: If `kernel_widths` and `error_rates` differ in
            length or are empty, `tolerance` is outside 0 to 1, or no
            width's error rate is within `tolerance`.
    """
    if len(kernel_widths) != len(error_rates) or len(kernel_widths) == 0:
        raise ValueError(
            f"kernel_widths ({len(kernel_widths)}) and error_rates "
            f"({len(error_rates)}) must be the same nonzero length"
        )
    if not 0 <= tolerance <= 1:
        raise ValueError(f"tolerance {tolerance} must be from 0 to 1")
    for kernel_width, error_rate in sorted(zip(kernel_widths, error_rates)):
        if error_rate <= tolerance:
            return kernel_width, kernel_width
    raise ValueError(
        f"no kernel width up to {max(kernel_widths)} px has an error rate "
        f"within {tolerance}"
    )
