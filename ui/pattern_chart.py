"""Compact result preview of the supplied scan and accepted size reflections."""
from matplotlib.figure import Figure
from matplotlib.ticker import MaxNLocator
import streamlit as st


def pattern_figure(pattern, centers, labels=(), *, window=None):
    figure = Figure(figsize=(5.7, 1.68), layout="constrained", facecolor="white")
    axes = figure.subplots()
    x, y = pattern.two_theta_deg, pattern.intensity
    if window is not None:
        lower, upper = window
        margin = .15 * (upper - lower)
        left, right = max(x[0], lower - margin), min(x[-1], upper + margin)
        visible = (x >= left) & (x <= right)
        axes.axvspan(lower, upper, color="#dbeaf7")
        axes.set_xlim(left, right)
        x, y = x[visible], y[visible]
    axes.plot(x, y, color="#204771", lw=1)
    axes.margins(x=0)
    axes.set_xlabel("2θ (degrees)", fontsize=11, labelpad=2)
    axes.set_ylabel("Intensity", fontsize=11, labelpad=3)
    axes.xaxis.set_major_locator(MaxNLocator(nbins=6))
    axes.yaxis.set_major_locator(MaxNLocator(nbins=3))
    axes.tick_params(labelsize=10, length=2, pad=2)
    for side in ("top", "right"):
        axes.spines[side].set_visible(False)
    for center in centers:
        axes.axvline(center, color="#b45309", lw=1.3, ls="--")
    for index, (center, label) in enumerate(zip(centers, labels)):
        axes.annotate(label, (center, 1), xycoords=axes.get_xaxis_transform(),
                      xytext=(0, -4 - 12 * (index % 2)), textcoords="offset points",
                      ha="center", va="top", fontsize=10, color="#9a3412",
                      bbox={"facecolor": "white", "edgecolor": "none", "pad": 0.5})
    return figure


def render_fit_window(pattern, center, window):
    st.pyplot(pattern_figure(pattern, [center], window=window), width="stretch",
              alt=f"Selected peak at {center:.4f}° 2θ. Shaded fit window from {window[0]:.4f}° to {window[1]:.4f}°.")
    st.caption("The dashed line marks your peak. The shaded fit window should include a little background on both sides.")


def render_pattern_chart(pattern, centers=(), *, labels=()):
    if centers:
        positions = ", ".join(f"{center:.4f}°" for center in centers)
        reflections = f" Reflections {', '.join(labels)}." if labels else ""
        alt = f"Original XRD scan with Scherrer size peaks marked at {positions} 2θ.{reflections}"
        caption = "Original XRD · Orange lines mark peaks used for the Scherrer size."
    else:
        alt = "Original XRD scan. No peaks contributed to a size estimate."
        caption = "Original XRD · No peaks contributed to a size estimate."
    st.pyplot(pattern_figure(pattern, centers, labels), alt=alt, width="stretch")
    st.caption(caption)
