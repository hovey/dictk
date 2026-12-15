"""Sweep the kernel width on the two speckle images with
`dictk.kernel_size.error_rate_sweep`, compare the error rates with the
stored ones, and recommend each image's smallest kernel with
`kernel_size_recommend`. Prints both tables and saves the error rate
plot.
"""

import matplotlib.pyplot as plt
import numpy as np

from dictk.image import read
from dictk.kernel_size import (
    DEFAULT_KERNEL_WIDTHS,
    error_rate_sweep,
    kernel_size_recommend,
)
from dictk.plot import kernel_size_error_plot

plt.rcParams.update({"font.family": "serif", "mathtext.fontset": "cm"})

IMAGES = {
    "SEM Steel": "sem_steel_silver_speckle.tif",
    "MSEM Titanium": "msem_titanium_silver_speckle.tif",
}
# The stored error rates, for every kernel width from 3 through 50 px.
STORED = {
    "SEM Steel": [0.9989, 0.9959, 0.9853, 0.9415, 0.8501, 0.647, 0.3521]
    + [0.1219, 0.0323, 0.0037, 0.0001]
    + [0.0] * 37,
    "MSEM Titanium": [0.9958, 0.9801, 0.9283, 0.8185, 0.6522, 0.4933]
    + [0.3231, 0.165, 0.0699, 0.018, 0.0025]
    + [0.0] * 37,
}
SHOWN = 7  # table rows: kernel widths 3, 5, ..., 15 px

widths = DEFAULT_KERNEL_WIDTHS
rates = {name: error_rate_sweep(image=read(path=path)) for name, path in IMAGES.items()}
stored = {name: np.array([STORED[name][w - 3] for w in widths]) for name in IMAGES}
recommended = {
    name: kernel_size_recommend(kernel_widths=widths, error_rates=rates[name])
    for name in IMAGES
}

print(
    "Table: Cross correlation error rate at kernel widths 3 to 15 px, "
    "measured with `error_rate_sweep` and from the stored baseline. Each "
    "measured rate counts 10,000 random kernels in a 120x120 px search area. "
    "{#tab-kss-error-rates}"
)
print()
# An HTML table, since a Markdown table cannot span columns: each image's
# name spans its measured and stored baseline columns.
print('<div class="table-wrapper"><table>')
print("<thead>")
print(
    '<tr><th rowspan="2">Kernel width</th>'
    + "".join(
        f'<th colspan="2" style="text-align: center;">{name}</th>' for name in IMAGES
    )
    + "</tr>"
)
print("<tr>" + "<th>measured</th><th>stored baseline</th>" * len(IMAGES) + "</tr>")
print("</thead>")
print("<tbody>")
for i, width in enumerate(widths[:SHOWN]):
    cells = "".join(
        f'<td style="text-align: right;">{value:.4f}</td>'
        for name in IMAGES
        for value in (rates[name][i], stored[name][i])
    )
    print(f"<tr><td>{width} px</td>{cells}</tr>")
print("</tbody>")
print("</table></div>")
print()
print(
    "Table: Each image's largest difference between its measured and stored "
    "baseline error rates, across every odd kernel width from 3 to 49 px, and "
    "its recommended kernel, the smallest with an error rate of at most 0.001. "
    "{#tab-kss-recommendation}"
)
print()
print(
    "| Image | Largest difference from stored baseline | Recommended kernel "
    "| `kernel_margin_width` |"
)
print("|---|---|---|---|")
for name in IMAGES:
    kernel_width, kernel_height = recommended[name]
    print(
        f"| {name} | {np.abs(rates[name] - stored[name]).max():.4f} "
        f"| {kernel_width}x{kernel_height} px | {(kernel_width - 1) // 2} px |"
    )

kernel_size_error_plot(
    kernel_widths=widths,
    error_rates=rates,
    recommended={name: recommended[name][0] for name in IMAGES},
    title="Cross correlation error rate\n10,000 correlations, 120x120 px search area",
    path="kernel_size_selection_recommendation.png",
)
