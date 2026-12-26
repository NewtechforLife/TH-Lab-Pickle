#!/usr/bin/env python3
"""Matplotlib figure layout pre-gates for TH-Lab (2026-12-26).

Display defects that recurred in the Study 29/33 audits and forced a figure rebuild, a
PDF recompile and a ZIP rebuild each time:

  * a legend placed inside the axes covered a data bar (Study 33 fig1(b) — the legend
    had to move below the axes with ``bbox_to_anchor``);
  * a value label inside a short bar was wider than the bar it sat in (Study 29 "7%"
    overlap);
  * a label placed just outside a bar end ran past the axes / figure edge and was
    clipped (Study 33 fig6(a) "+0.64").

Usage in ``src/make_figures.py`` right before ``savefig``::

    import figure_checks as fc
    findings = fc.figure_layout_findings(fig)      # legend vs bars/data, label vs bar, clipping
    if findings:
        raise SystemExit("figure layout gate failed:\\n" + "\\n".join(findings))
    fig.savefig(...)

Every check calls ``fig.canvas.draw()`` first so window extents are in final display
pixels. A study folder stays self-contained: copy this file into ``src/`` next to
``empirical_checks.py`` and import it the same way.

Checks
------
check_legend_bar_overlap(fig, axes=None, tol_px=1.5, include_data=False)
    The legend's bbox may not intersect any bar (``Rectangle`` patch) of the same axes.
    With ``include_data=True`` it may also not contain a data vertex of a line or a
    scatter point. ``include_axes_interior=True`` flags any legend drawn inside the
    axes data area even over empty space (off by default: an inner legend in an empty
    corner is legitimate).

check_bar_label_fit(fig, axes=None, tol_px=0.5)
    A text label whose center sits inside a bar must fit inside that bar's width and
    height.

check_text_clipped(fig, axes=None, tol_px=0.5)
    A text label (inside the axes frame) must lie inside the figure bbox — otherwise it
    is cut off by the figure edge.

figure_layout_findings(fig, ...)
    Run all three checks and return one combined list of finding strings.
"""

from __future__ import annotations

import math
from typing import Iterable

import matplotlib
from matplotlib.collections import PathCollection
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle
from matplotlib.text import Text

__all__ = [
    "bar_patches",
    "check_legend_bar_overlap",
    "check_bar_label_fit",
    "check_text_clipped",
    "figure_layout_findings",
    "assert_figure_layout",
]


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------

def _draw(fig):
    """Draw the figure and return the renderer (window extents are final after draw)."""
    try:
        fig.canvas.draw()
        renderer = fig.canvas.get_renderer()
    except AttributeError:  # pragma: no cover - non-Agg canvases without get_renderer
        fig.canvas.draw()
        renderer = None
    return renderer


def _extent(artist, renderer):
    """Window extent of an artist, or None when it has no drawn area."""
    if not artist.get_visible():
        return None
    try:
        bb = artist.get_window_extent(renderer)
    except Exception:  # noqa: BLE001 - a textless / empty artist
        return None
    if bb is None or not (math.isfinite(bb.x0) and math.isfinite(bb.y0)
                          and math.isfinite(bb.x1) and math.isfinite(bb.y1)):
        return None
    return bb


def _overlap(a, b, tol: float) -> tuple[float, float]:
    """Intersection width and height of two bboxes (0 when they do not overlap > tol)."""
    w = min(a.x1, b.x1) - max(a.x0, b.x0)
    h = min(a.y1, b.y1) - max(a.y0, b.y0)
    return (w if w > tol else 0.0, h if h > tol else 0.0)


def _axes_label(ax, index: int) -> str:
    title = (ax.get_title() or "").strip()
    return f"axes[{index}]" + (f" '{title[:48]}'" if title else "")


def bar_patches(ax) -> list[Rectangle]:
    """Every bar ``Rectangle`` patch of an axes (ax.patches + bar containers, deduped)."""
    out: list[Rectangle] = []
    seen: set[int] = set()
    for p in list(ax.patches):
        if isinstance(p, Rectangle) and id(p) not in seen:
            seen.add(id(p))
            out.append(p)
    for c in list(getattr(ax, "containers", []) or []):
        for p in list(getattr(c, "patches", []) or []):
            if isinstance(p, Rectangle) and id(p) not in seen:
                seen.add(id(p))
                out.append(p)
    return out


def _legend_text(legend) -> str:
    try:
        labels = [t.get_text() for t in legend.get_texts() if t.get_text()]
    except Exception:  # noqa: BLE001
        labels = []
    return "/".join(labels)[:60]


def _data_points(ax) -> Iterable[tuple[str, object, object]]:
    """(kind, artist, display-coordinate points) for lines and scatter collections."""
    for line in list(ax.lines):
        if not isinstance(line, Line2D) or not line.get_visible():
            continue
        xy = line.get_xydata()
        if xy is None or len(xy) == 0:
            continue
        try:
            pts = line.get_transform().transform(xy)
        except Exception:  # noqa: BLE001
            continue
        yield ("line", line, pts)
    for coll in list(ax.collections):
        if not isinstance(coll, PathCollection) or not coll.get_visible():
            continue
        offs = coll.get_offsets()
        if offs is None or len(offs) == 0:
            continue
        try:
            pts = coll.get_offset_transform().transform(offs)
        except Exception:  # noqa: BLE001
            continue
        yield ("scatter", coll, pts)


# ---------------------------------------------------------------------------
# checks
# ---------------------------------------------------------------------------

def check_legend_bar_overlap(fig, axes=None, *, tol_px: float = 1.5,
                             include_data: bool = False,
                             include_axes_interior: bool = False) -> list[str]:
    """Legend bbox vs bar patches (and optionally data vertices / the axes interior).

    Returns finding strings. A legend wholly outside the axes (bbox_to_anchor) never
    overlaps a bar and passes.
    """
    renderer = _draw(fig)
    findings: list[str] = []
    for i, ax in enumerate(list(axes) if axes is not None else list(fig.axes)):
        legend = ax.get_legend()
        if legend is None:
            continue
        lb = _extent(legend, renderer)
        if lb is None:
            continue
        name = _axes_label(ax, i)
        text = _legend_text(legend)
        for j, patch in enumerate(bar_patches(ax)):
            pb = _extent(patch, renderer)
            if pb is None:
                continue
            w, h = _overlap(lb, pb, tol_px)
            if w and h:
                findings.append(
                    f"{name}: legend ({text}) overlaps bar #{j} by {w:.0f}x{h:.0f} px "
                    f"[legend {lb.x0:.0f},{lb.y0:.0f}-{lb.x1:.0f},{lb.y1:.0f}; "
                    f"bar {pb.x0:.0f},{pb.y0:.0f}-{pb.x1:.0f},{pb.y1:.0f}]"
                )
        if include_axes_interior:
            ab = ax.get_window_extent(renderer)
            w, h = _overlap(lb, ab, tol_px)
            if w and h:
                findings.append(
                    f"{name}: legend ({text}) is drawn inside the axes data area "
                    f"({w:.0f}x{h:.0f} px) — move it outside with bbox_to_anchor"
                )
        if include_data:
            for kind, artist, pts in _data_points(ax):
                inside = 0
                for x, y in pts:
                    if lb.x0 - tol_px <= x <= lb.x1 + tol_px and lb.y0 - tol_px <= y <= lb.y1 + tol_px:
                        inside += 1
                if inside:
                    lab = artist.get_label() or ""
                    findings.append(
                        f"{name}: legend ({text}) covers {inside} {kind} point(s) "
                        f"'{lab[:40]}'"
                    )
    return findings


def check_bar_label_fit(fig, axes=None, *, tol_px: float = 0.5) -> list[str]:
    """A text label whose center sits inside a bar must fit inside that bar.

    Covers ``ax.text(...)`` value labels and ``Axes.bar_label`` texts. Returns finding
    strings when the text bbox is wider or taller than its bar (beyond ``tol_px``).
    """
    renderer = _draw(fig)
    findings: list[str] = []
    for i, ax in enumerate(list(axes) if axes is not None else list(fig.axes)):
        bars = [(j, p, _extent(p, renderer)) for j, p in enumerate(bar_patches(ax))]
        bars = [(j, p, bb) for j, p, bb in bars if bb is not None]
        if not bars:
            continue
        name = _axes_label(ax, i)
        texts: list[Text] = [t for t in list(ax.texts) if isinstance(t, Text)]
        for c in list(getattr(ax, "containers", []) or []):
            for t in list(getattr(c, "labels", []) or []):
                if isinstance(t, Text) and t not in texts:
                    texts.append(t)
        for t in texts:
            label = str(t.get_text() or "").strip()
            if not label:
                continue
            tb = _extent(t, renderer)
            if tb is None or tb.width <= 0 or tb.height <= 0:
                continue
            cx, cy = (tb.x0 + tb.x1) / 2.0, (tb.y0 + tb.y1) / 2.0
            for j, _p, bb in bars:
                if not (bb.x0 <= cx <= bb.x1 and bb.y0 <= cy <= bb.y1):
                    continue
                over_w = max(0.0, bb.x0 - tb.x0) + max(0.0, tb.x1 - bb.x1)
                over_h = max(0.0, bb.y0 - tb.y0) + max(0.0, tb.y1 - bb.y1)
                if over_w > tol_px or over_h > tol_px:
                    findings.append(
                        f"{name}: bar label '{label[:30]}' does not fit bar #{j} "
                        f"(text {tb.width:.0f}x{tb.height:.0f} px vs bar {bb.width:.0f}x{bb.height:.0f} px, "
                        f"overflow {over_w:.0f}x{over_h:.0f} px)"
                    )
                break
    return findings


def check_text_clipped(fig, axes=None, *, tol_px: float = 0.5) -> list[str]:
    """A text label drawn in the axes must lie inside the figure bbox (no edge clipping).

    Text centered outside the axes frame is a label placed just past a bar end; it is
    clipped only when its bbox leaves the figure. Returns finding strings.
    """
    renderer = _draw(fig)
    fb = fig.bbox
    findings: list[str] = []
    for i, ax in enumerate(list(axes) if axes is not None else list(fig.axes)):
        name = _axes_label(ax, i)
        texts: list[Text] = [t for t in list(ax.texts) if isinstance(t, Text)]
        for c in list(getattr(ax, "containers", []) or []):
            for t in list(getattr(c, "labels", []) or []):
                if isinstance(t, Text) and t not in texts:
                    texts.append(t)
        for t in texts:
            label = str(t.get_text() or "").strip()
            if not label:
                continue
            tb = _extent(t, renderer)
            if tb is None or tb.width <= 0:
                continue
            if tb.x0 < fb.x0 - tol_px or tb.x1 > fb.x1 + tol_px \
                    or tb.y0 < fb.y0 - tol_px or tb.y1 > fb.y1 + tol_px:
                findings.append(
                    f"{name}: label '{label[:30]}' is clipped at the figure edge "
                    f"(text {tb.x0:.0f},{tb.y0:.0f}-{tb.x1:.0f},{tb.y1:.0f} vs figure "
                    f"{fb.x0:.0f},{fb.y0:.0f}-{fb.x1:.0f},{fb.y1:.0f})"
                )
    return findings


def figure_layout_findings(fig, axes=None, *, tol_px: float = 1.5,
                           include_data: bool = False,
                           include_axes_interior: bool = False) -> list[str]:
    """Run the legend, bar-label and clipping checks on a drawn-ready figure."""
    findings: list[str] = []
    findings.extend(check_legend_bar_overlap(
        fig, axes, tol_px=tol_px, include_data=include_data,
        include_axes_interior=include_axes_interior))
    findings.extend(check_bar_label_fit(fig, axes, tol_px=max(0.5, tol_px / 3.0)))
    findings.extend(check_text_clipped(fig, axes, tol_px=max(0.5, tol_px / 3.0)))
    return findings


def assert_figure_layout(fig, axes=None, **kwargs) -> None:
    """Raise ValueError when any layout finding is present (use right before savefig)."""
    findings = figure_layout_findings(fig, axes, **kwargs)
    if findings:
        raise ValueError("figure layout gate failed:\n" + "\n".join(findings))
