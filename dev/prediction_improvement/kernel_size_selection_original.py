"""Redraw the original error rate figure by running
`subset_size_errors` from `xcorr_quickplot.py`, unchanged, and save it.
"""

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402

from xcorr_quickplot import subset_size_errors  # noqa: E402

subset_size_errors()
plt.savefig("kernel_size_selection_original.png", dpi=200, bbox_inches="tight")
