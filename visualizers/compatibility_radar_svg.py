"""6-Axis Compatibility Radar SVG Visualizer.

Generates a clean, theme-aware hexagonal radar chart plotting all six
Trinetri compatibility pillars with exact percentage annotations.
"""

import html
import math
from typing import List

from engines.compatibility.schemas import PillarScore


def generate_compatibility_radar_svg(
    pillars: List[PillarScore],
    theme_mode: str = "light",
    size: int = 380,
) -> str:
    """Generates a scalable 6-axis hexagonal radar SVG for the compatibility pillars."""
    is_dark = theme_mode == "dark"
    cx = size / 2.0
    cy = size / 2.0
    max_r = size * 0.33

    grid_stroke = "#38332E" if is_dark else "#DDD6C9"
    axis_stroke = "#44403C" if is_dark else "#D6CFC2"
    label_color = "#E7E5E4" if is_dark else "#292524"
    score_color = "#FBBF24" if is_dark else "#B45309"
    poly_fill = "rgba(245, 158, 11, 0.24)" if is_dark else "rgba(217, 119, 6, 0.20)"
    poly_stroke = "#F59E0B" if is_dark else "#B45309"
    dot_fill = "#FBBF24" if is_dark else "#D97706"
    dot_stroke = "#181513" if is_dark else "#FFFFFF"

    n = len(pillars) or 6
    svg: List[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}" '
        f'width="100%" height="100%" style="max-width:{size}px;display:block;margin:0 auto;" '
        f'class="compat-radar-svg" role="img" aria-label="6-Pillar Compatibility Radar Chart">',
    ]

    # Concentric grid polygons (25%, 50%, 75%, 100%)
    for ring_pct in (0.25, 0.50, 0.75, 1.0):
        r = max_r * ring_pct
        pts: List[str] = []
        for i in range(n):
            angle = -math.pi / 2.0 + (2.0 * math.pi * i / n)
            x = cx + r * math.cos(angle)
            y = cy + r * math.sin(angle)
            pts.append(f"{x:.1f},{y:.1f}")
        dash = ' stroke-dasharray="3,3"' if ring_pct < 1.0 else ""
        svg.append(
            f'<polygon points="{" ".join(pts)}" fill="none" stroke="{grid_stroke}" '
            f'stroke-width="{"1.5" if ring_pct == 1.0 else "1"}"{dash} />'
        )

    # Radial axis lines & labels
    data_points: List[str] = []
    vertex_coords: List[tuple[float, float, PillarScore]] = []

    for i, pillar in enumerate(pillars):
        angle = -math.pi / 2.0 + (2.0 * math.pi * i / n)
        ax_x = cx + max_r * math.cos(angle)
        ax_y = cy + max_r * math.sin(angle)
        svg.append(
            f'<line x1="{cx:.1f}" y1="{cy:.1f}" x2="{ax_x:.1f}" y2="{ax_y:.1f}" '
            f'stroke="{axis_stroke}" stroke-width="1" />'
        )

        # Data point
        r_val = max_r * max(0.05, min(1.0, pillar.score / 100.0))
        vx = cx + r_val * math.cos(angle)
        vy = cy + r_val * math.sin(angle)
        data_points.append(f"{vx:.1f},{vy:.1f}")
        vertex_coords.append((vx, vy, pillar))

        # Label positioning
        lbl_r = max_r + 28.0
        lx = cx + lbl_r * math.cos(angle)
        ly = cy + lbl_r * math.sin(angle)
        cos_a = math.cos(angle)
        if abs(cos_a) < 0.2:
            anchor = "middle"
        elif cos_a > 0:
            anchor = "start"
        else:
            anchor = "end"
        dy_offset = -4.0 if math.sin(angle) < -0.5 else (10.0 if math.sin(angle) > 0.5 else 2.0)

        svg.append(
            f'<text x="{lx:.1f}" y="{ly + dy_offset:.1f}" text-anchor="{anchor}" '
            f'fill="{label_color}" font-family="Cinzel, serif" font-size="11" font-weight="700">'
            f'{html.escape(pillar.short_label)}</text>'
        )
        svg.append(
            f'<text x="{lx:.1f}" y="{ly + dy_offset + 14:.1f}" text-anchor="{anchor}" '
            f'fill="{score_color}" font-family="JetBrains Mono, monospace" font-size="10.5" font-weight="700">'
            f'{pillar.score:.0f}%</text>'
        )

    # Data polygon
    if data_points:
        svg.append(
            f'<polygon points="{" ".join(data_points)}" fill="{poly_fill}" '
            f'stroke="{poly_stroke}" stroke-width="2.5" stroke-linejoin="round" />'
        )

    # Vertex dots
    for vx, vy, pillar in vertex_coords:
        svg.append(
            f'<circle cx="{vx:.1f}" cy="{vy:.1f}" r="4.5" fill="{dot_fill}" '
            f'stroke="{dot_stroke}" stroke-width="2">'
            f'<title>{html.escape(pillar.name)}: {pillar.score:.1f}% ({html.escape(pillar.grade)})</title>'
            f'</circle>'
        )

    svg.append("</svg>")
    return "\n".join(svg)
