"""Draw the 120x120 px search area that `error_rate_sweep` cuts its
kernels from, at the center of each speckle image, and save the figure.
"""

import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

from dictk.image import read

plt.rcParams.update({"font.family": "serif", "mathtext.fontset": "cm"})

IMAGES = {
    "SEM Steel": "sem_steel_silver_speckle.tif",
    "MSEM Titanium": "msem_titanium_silver_speckle.tif",
}
SEARCH_WIDTH = 120  # px, the `error_rate_sweep` default
SEARCH_HEIGHT = 120  # px

fig, axes = plt.subplots(nrows=1, ncols=2, figsize=(9.0, 4.6))
for ax, (name, path) in zip(axes, IMAGES.items()):
    image = read(path=path)
    height, width = image.shape
    # The same centering `error_rate_sweep` uses.
    top = (height - SEARCH_HEIGHT) // 2
    left = (width - SEARCH_WIDTH) // 2
    right = left + SEARCH_WIDTH
    bottom = top + SEARCH_HEIGHT
    ax.imshow(image, cmap="gray", origin="upper", extent=(0, width, height, 0))
    ax.add_patch(
        Rectangle(
            (left, top),
            SEARCH_WIDTH,
            SEARCH_HEIGHT,
            fill=False,
            edgecolor="red",
            linewidth=1.5,
        )
    )
    ax.text(
        (left + right) / 2,
        top - 3,
        f"{SEARCH_WIDTH} px",
        color="red",
        ha="center",
        va="bottom",
        fontsize=10,
        bbox={"facecolor": "white", "edgecolor": "none", "pad": 1.0},
    )
    ax.text(
        left - 3,
        (top + bottom) / 2,
        f"{SEARCH_HEIGHT} px",
        color="red",
        ha="right",
        va="center",
        rotation=90,
        fontsize=10,
        bbox={"facecolor": "white", "edgecolor": "none", "pad": 1.0},
    )
    ax.set_xticks([0, left, right, width])
    ax.set_yticks([0, top, bottom, height])
    ax.set_xlabel("$x$ (px)")
    ax.set_ylabel("$y$ (px)")
    ax.set_title(f"{name}, {width}x{height} px")

fig.tight_layout()
fig.savefig("kernel_size_selection_search_area.png", dpi=200, bbox_inches="tight")
