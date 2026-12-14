"""Plot the two synthetic FCC Al experiments from their fitted results."""

from matplotlib.figure import Figure


def plot_results(rows, destination):
    """Write a three-panel PNG using percentages for both strain inputs and estimates."""
    ink, muted, grid = "#163647", "#475f6c", "#dce6eb"
    blue, orange, teal = "#306299", "#bd5017", "#007768"
    fig = Figure(figsize=(12.5, 4.8), facecolor="white")
    width, size, strain = (fig.add_axes([x, .18, w, .61])
                           for x, w in ((.062, .224), (.425, .282), (.755, .222)))
    for ax, title, xlabel in [
        (width, "A   Instrument width", "Assumed FWHM (° 2θ)"),
        (size, "B   Domain size", "Estimated size (nm)"),
        (strain, "C   Microstrain", "Relative strain error (%)"),
    ]:
        ax.set_title(title, loc="left", pad=47, fontsize=14, weight="bold", color=ink)
        ax.set_xlabel(xlabel, labelpad=8, fontsize=11, color=ink)
        ax.spines[:].set_visible(False)
        ax.tick_params(colors=muted, length=0, pad=6, labelsize=10)
        ax.set_axisbelow(True)
        ax.grid(axis="y" if ax is width else "x", color=grid, lw=.8)

    # Reuse each unstrained profile at three assumed instrument widths.
    width.axhline(0, color=muted, lw=1)
    width.axvline(.05, color=muted, lw=1, ls="--")
    for domain, color, marker in [(40, blue, "o"), (100, ink, "s")]:
        points = sorted((r["assumed_fwhm_deg"], 100 * (r["scherrer_nm"] / domain - 1))
                        for r in rows if r["true_size_nm"] == domain and not r["true_strain_pct"])
        width.plot(*zip(*points), marker=marker, ms=7, lw=2.2, color=color,
                   mfc="white" if domain == 40 else color, mew=1.7, label=f"{domain} nm")
    width.set_xticks([.04, .05, .06], ["0.040", "0.050", "0.060"])
    width.set_xlim(.038, .062)
    width.set_ylim(-13, 15)
    width.set_ylabel("Scherrer size error (%)", color=ink, fontsize=11)
    width.text(.0505, -11, "Simulated width", fontsize=9, color=muted)

    # Each row across the two right-hand panels describes the same five-peak scan.
    scans = sorted((r for r in rows if r["true_strain_pct"]),
                   key=lambda r: (r["true_size_nm"], r["true_strain_pct"]))
    y = range(len(scans))
    for ax in (size, strain):
        ax.set_ylim(len(scans) - .5, -.5)
        ax.axhspan(2.5, 5.5, color="#f1f6f8", zorder=-1)
    size.set_yticks(y, [f'{r["true_size_nm"]:g} nm     {r["true_strain_pct"]:.1f}%' for r in scans])
    size.text(-.02, 1.05, "Input size / strain", transform=size.transAxes,
              ha="right", fontsize=10, color=muted)
    size.set_xlim(0, 105)
    size.set_xticks(range(0, 101, 20))
    for i, row in enumerate(scans):
        size.vlines(row["true_size_nm"], i - .5, i + .5, color=muted, ls="--", lw=1.4,
                    label="Input" if i == 0 else None)
        size.hlines(i, row["scherrer_nm"], row["wh_nm"], color="#aac0cc", lw=1.5)
    size.scatter([r["scherrer_nm"] for r in scans], y, s=50, color=orange,
                 label="Scherrer", zorder=3)
    size.scatter([r["wh_nm"] for r in scans], y, s=50, color=teal, marker="D",
                 label="W–H", zorder=3)

    errors = [100 * (r["wh_strain_pct"] / r["true_strain_pct"] - 1) for r in scans]
    strain.set_yticks([])
    strain.set_xlim(-8, 0)
    strain.set_xticks([-6, -4, -2, 0])
    strain.barh(y, errors, height=.42, color=teal)
    for i, error in enumerate(errors):
        strain.text(error - .2, i, f"{error:.2f}", ha="right", va="center", fontsize=10, color=ink)
    strain.text(0, 1.06, "Williamson–Hall (W–H)", transform=strain.transAxes,
                fontsize=11, color=teal)
    for ax in (width, size):
        ax.legend(loc="lower left", bbox_to_anchor=(0, 1.02), ncol=3, frameon=False,
                  handlelength=1.5, handletextpad=.5, columnspacing=1, borderaxespad=0,
                  fontsize=10, labelcolor=ink)
    fig.savefig(destination, format="png", dpi=112)
