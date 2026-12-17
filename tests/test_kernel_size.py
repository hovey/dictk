import numpy as np
import pytest

from dictk.kernel_size import (
    DEFAULT_KERNEL_WIDTHS,
    error_rate_sweep,
    kernel_size_recommend,
)
from dictk.rosta import rosta


def _sweep_kwargs(**overrides):
    kwargs = dict(
        image=rosta(width=100, height=100, density=0.4),
        kernel_widths=(3, 7, 15),
        search_width=60,
        search_height=60,
        count=300,
    )
    kwargs.update(overrides)
    return kwargs


def test_error_rate_sweep_requires_keyword_arguments():
    with pytest.raises(TypeError):
        error_rate_sweep(rosta(width=100, height=100))  # type: ignore[misc]


def test_default_kernel_widths_are_odd_from_3_to_49():
    assert DEFAULT_KERNEL_WIDTHS[0] == 3
    assert DEFAULT_KERNEL_WIDTHS[-1] == 49
    assert all(width % 2 == 1 for width in DEFAULT_KERNEL_WIDTHS)
    assert len(DEFAULT_KERNEL_WIDTHS) == 24


def test_error_rate_sweep_falls_to_zero_as_kernel_grows():
    rates = error_rate_sweep(**_sweep_kwargs())
    assert rates.shape == (3,)
    assert rates[0] > 0.5
    assert rates[-1] == 0.0
    assert np.all(np.diff(rates) <= 0)


def test_error_rate_sweep_is_repeatable_with_a_seed():
    first = error_rate_sweep(**_sweep_kwargs(random_seed=7))
    second = error_rate_sweep(**_sweep_kwargs(random_seed=7))
    np.testing.assert_array_equal(first, second)


def test_error_rate_sweep_ignores_brightness_and_contrast():
    # The method normalizes the whole image first, so an affine change
    # of intensity gives the same rates.
    image = rosta(width=100, height=100, density=0.4).astype(np.float64)
    plain = error_rate_sweep(**_sweep_kwargs(image=image))
    shifted = error_rate_sweep(**_sweep_kwargs(image=3.0 * image + 50.0))
    np.testing.assert_array_equal(plain, shifted)


def test_error_rate_sweep_counts_a_tie_as_a_miss():
    # A 4 px period repeats every kernel elsewhere in the search area,
    # so each true position only ties for the peak.
    rows, columns = np.indices((100, 100))
    image = ((rows % 4 < 2) ^ (columns % 4 < 2)).astype(np.float64)
    rates = error_rate_sweep(**_sweep_kwargs(image=image, kernel_widths=(3, 7)))
    np.testing.assert_array_equal(rates, [1.0, 1.0])


def test_error_rate_sweep_matches_brute_force_search():
    # A direct sum-of-products search over every shift agrees with the
    # FFT correlation's misses. A tie with another shift is a miss.
    image = rosta(width=40, height=40, density=0.4).astype(np.float64)
    width, count = 5, 50
    rate = error_rate_sweep(
        image=image,
        kernel_widths=(width,),
        search_width=30,
        search_height=30,
        count=count,
        random_seed=3,
    )[0]
    pixels = (image - image.mean()) / image.std()
    area = pixels[5:35, 5:35]
    rng = np.random.default_rng(3)
    span = 30 - width + 1
    rows = rng.integers(0, span, size=count)
    columns = rng.integers(0, span, size=count)
    windows = np.lib.stride_tricks.sliding_window_view(area, (width, width))
    misses = 0
    for row, column in zip(rows, columns):
        kernel = area[row : row + width, column : column + width]
        scores = (windows * kernel).sum(axis=(2, 3))
        true_score = scores[row, column]
        scores[row, column] = -np.inf
        misses += scores.max() >= true_score
    assert rate == misses / count


@pytest.mark.parametrize(
    "overrides, match",
    [
        (dict(image=np.zeros((100, 100))), "constant"),
        (dict(image=np.ones((100, 100, 3))), "2D"),
        (dict(search_width=101), "exceeds image"),
        (dict(kernel_widths=(4,)), "odd"),
        (dict(kernel_widths=(1,)), "odd"),
        (dict(kernel_widths=(61,)), "exceeds search area"),
        (dict(count=0), "count"),
    ],
)
def test_error_rate_sweep_invalid_arguments_raise(overrides, match):
    with pytest.raises(ValueError, match=match):
        error_rate_sweep(**_sweep_kwargs(**overrides))


def test_kernel_size_recommend_returns_first_width_within_tolerance():
    widths = (3, 5, 7, 9, 11)
    rates = (0.9, 0.2, 0.002, 0.0005, 0.0)
    assert kernel_size_recommend(kernel_widths=widths, error_rates=rates) == (9, 9)
    assert kernel_size_recommend(
        kernel_widths=widths, error_rates=rates, tolerance=0.0
    ) == (11, 11)
    assert kernel_size_recommend(
        kernel_widths=widths, error_rates=rates, tolerance=0.5
    ) == (5, 5)


def test_kernel_size_recommend_sorts_widths_first():
    assert kernel_size_recommend(
        kernel_widths=(11, 3, 7), error_rates=(0.0, 0.9, 0.0)
    ) == (7, 7)


@pytest.mark.parametrize(
    "overrides, match",
    [
        (dict(error_rates=(0.5,)), "same nonzero length"),
        (dict(kernel_widths=(), error_rates=()), "same nonzero length"),
        (dict(tolerance=1.5), "tolerance"),
        (dict(tolerance=-0.1), "tolerance"),
        (dict(error_rates=(0.9, 0.5)), "no kernel width"),
    ],
)
def test_kernel_size_recommend_invalid_arguments_raise(overrides, match):
    kwargs = dict(kernel_widths=(3, 5), error_rates=(0.9, 0.0)) | overrides
    with pytest.raises(ValueError, match=match):
        kernel_size_recommend(**kwargs)
