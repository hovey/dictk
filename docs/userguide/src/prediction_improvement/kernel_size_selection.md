# Kernel Size Selection

## Data and Methods Provenance

We copied two speckle images from the `doc-msem` branch of `hdic`, at
`hdic/test_data/test_file.tif` and `hdic/test_data/msem_test_file.tif`.
The table gives each image's name before and after the copy:

<details>
<summary><code>kernel_size_selection_previews.py</code></summary>

```python
<!-- cmdrun cat kernel_size_selection_previews.py -->
```

</details>

```text
<!-- cmdrun python3 kernel_size_selection_previews.py -->
```

| before | after | Preview |
|---|---|---|
| `test_file.tif` | [`sem_steel_silver_speckle.tif`](sem_steel_silver_speckle.tif) | <a href="sem_steel_silver_speckle_preview.png" target="_blank" rel="noopener"><img src="sem_steel_silver_speckle_preview.png" alt="sem_steel_silver_speckle.tif, a 200 by 200 pixel speckle image" /></a> |
| `msem_test_file.tif` | [`msem_titanium_silver_speckle.tif`](msem_titanium_silver_speckle.tif) | <a href="msem_titanium_silver_speckle_preview.png" target="_blank" rel="noopener"><img src="msem_titanium_silver_speckle_preview.png" alt="msem_titanium_silver_speckle.tif, a 200 by 200 pixel speckle image" /></a> |

Click a preview to open it in its own tab.

The methods come from the same branch, at
`hdic/src/hdic/xcorr_quickplot.py` and `hdic/src/hdic/xcorr_pytorch.py`:

<details>
<summary><code>xcorr_quickplot.py</code></summary>

```python
<!-- cmdrun cat xcorr_quickplot.py -->
```

</details>

<details>
<summary><code>xcorr_pytorch.py</code></summary>

```python
<!-- cmdrun cat xcorr_pytorch.py -->
```

</details>

## Miss and Error Rate

A kernel too small for its speckle pattern cannot pick out its own
position. We test a kernel by cutting it from a known position inside
a search area. We then find it again by cross correlation over that
same area. A kernel misses when the correlation peak is not where it
was cut. The error rate is the fraction of kernels that miss. It runs
from 0, when no kernel misses, to 1, when every kernel misses.

## Original Error Rate Analysis (Historical Baseline)

The original figure plots the error rates stored in
`subset_size_errors`, a function in `xcorr_quickplot.py`. We redraw it
by running that function unchanged. It is the baseline for the sweep
in the next section.

<details>
<summary><code>kernel_size_selection_original.py</code></summary>

```python
<!-- cmdrun cat kernel_size_selection_original.py -->
```

</details>

<!-- cmdrun python3 kernel_size_selection_original.py -->

<figure id="fig-kss-original">
    <img src="kernel_size_selection_original.png" alt="error rate against subset side length from 0 to 50 pixels, for SEM Steel in blue and MSEM Titanium in orange, with a point at every integer width from 3 to 50; both curves start near 1.0, cross near 0.33 at 9 pixels, and reach 0 by 14 pixels" />
    <figcaption>Original cross correlation error rate against kernel side length, at every integer width from 3 to 50 px, with 10,000 kernels per width in a 120x120 px search area. The axis label keeps the original term, subset.</figcaption>
</figure>

The stored rates cover every width, even and odd. Both images first
reach an error rate of 0 at a kernel side length of 14 px. At kernel
side length 13 px, SEM Steel has an error rate of 0.0001 (1 miss per
10,000 correlations), and MSEM Titanium has an error rate of 0.0025 (25
misses per 10,000 correlations).

## Reproducing the Baseline

We measure how small is too small with
[`dictk.kernel_size`](../api/dictk/kernel_size.html). For each odd
kernel width from 3 to 49 px, `error_rate_sweep` cuts 10,000 kernels
at random positions inside a 120x120 px search area at the image center.
It finds each kernel again by cross correlation over that same area.

<details>
<summary><code>kernel_size_selection_search_area.py</code></summary>

```python
<!-- cmdrun cat kernel_size_selection_search_area.py -->
```

</details>

<!-- cmdrun python3 kernel_size_selection_search_area.py -->

<figure id="fig-kss-search-area">
    <img src="kernel_size_selection_search_area.png" alt="two 200 by 200 pixel speckle images side by side, SEM Steel on the left with small dense speckles and MSEM Titanium on the right with larger, sparser speckles; each has a red square outlining the 120 by 120 pixel search area at its center, from 40 to 160 px on both the x and y axes, labeled 120 px on its top and left edges" />
    <figcaption>The 120x120 px search area (red) at the center of each 200x200 px image, SEM Steel (left) and MSEM Titanium (right). It spans 40 px to 160 px in both $x$ and $y$. Every kernel is cut from inside it and found again over it.</figcaption>
</figure>

The cross correlation is a plain sum of products. The whole image is
shifted to zero mean and scaled to unit standard deviation once, and no
window is normalized on its own. That is the method the stored error
rates came from. It is not the correlation that
[`dictk.translation.locate`](../api/dictk/translation.html#locate)
uses. `locate` runs a phase correlation, which divides the cross power
spectrum by its own magnitude. The error rates below therefore measure
the original method, not `locate`. `kernel_size_recommend` then
returns the smallest width whose error rate is at most 0.001:

<details>
<summary><code>kernel_size_selection_recommendation.py</code></summary>

```python
<!-- cmdrun cat kernel_size_selection_recommendation.py -->
```

</details>

<!-- cmdrun python3 kernel_size_selection_recommendation.py -->

The measured rates match the stored baseline. The largest difference is
0.0078 on SEM Steel and 0.0081 on MSEM Titanium. Each rate counts
10,000 random kernels, so its sampling noise reaches 0.005 at a rate
near 0.5. The stored baseline comes from a different random draw.

SEM Steel needs a 13x13 px kernel, and MSEM Titanium a 15x15 px kernel.
MSEM Titanium's 13 px kernel misses 0.3% of the time, above the 0.001
tolerance. For `locate_warp`, those widths are a `kernel_margin_width`
of 6 px and 7 px. These margins come from the plain cross correlation
above. `locate_warp` starts from a phase correlation, so its own error
rates at these widths are not yet measured.

<figure id="fig-kss-error-rate">
    <img src="kernel_size_selection_recommendation.png" alt="error rate against kernel side length from 0 to 50 pixels, for SEM Steel in blue and MSEM Titanium in orange; both curves start near 1.0 at 3 pixels, cross near 0.33 at 9 pixels, and reach 0 by 15 pixels; a dashed blue line marks 13 pixels and a dashed orange line marks 15 pixels" />
    <figcaption>Cross correlation error rate against kernel side length, at the odd widths 3 to 49 px, with 10,000 kernels per width in a 120x120 px search area. Dashed lines mark each image's recommended width, the smallest with an error rate of at most 0.001: 13 px for SEM Steel and 15 px for MSEM Titanium.</figcaption>
</figure>

## Kernel Size Recommendation

The baseline uses a correlation that `dictk` does not provide. A kernel
size recommendation for `dictk` must come from the trackers `dictk`
provides. Three of them track a kernel through a search area:

Table: The three `dictk` trackers a kernel size recommendation can be measured with. {#tab-kss-trackers}

| Tracker | Correlation | Kernel | Output |
|---|---|---|---|
| [`translation.locate`](../api/dictk/translation.html#locate) | FFT phase correlation | `2 * kernel_margin` px | whole pixel, `PixelCoordinate` |
| [`translation.locate_subpixel`](../api/dictk/translation.html#locate_subpixel) | FFT phase correlation, upsampled peak | `2 * kernel_margin` px | fractional pixel, `SubpixelCoordinate` |
| [`warp.locate`](../api/dictk/warp.html#locate) / [`grid.locate_warp`](../api/dictk/grid.html#locate_warp) | `locate` start, then IC-GN | `2 * kernel_margin + 1` px | fractional pixel, `SubpixelCoordinate`, and its ZNSSD |

Continue to [Seed Propagation](./seed_propagation.md).
