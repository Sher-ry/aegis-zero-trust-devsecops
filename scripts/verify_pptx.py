"""
Programmatic QA verifier for Defense_Presentation_Slides.pptx.
Checks slide count, shape bounds, picture aspect ratios, font sizes,
speaker notes presence, wrapped table/text height expansion, footer collisions,
pairwise 2D bounding-box overlaps, and renders accurate word-wrapped Pillow previews.
"""
from __future__ import annotations

import io
from argparse import ArgumentParser
from pathlib import Path
from typing import List, Tuple

from PIL import Image, ImageDraw, ImageFont
from pptx import Presentation
from pptx.enum.text import PP_ALIGN

ROOT = Path(__file__).resolve().parents[1]
PPTX_PATH = ROOT / "reports" / "Defense_Presentation_Slides.pptx"
PREVIEW_DIR = ROOT / ".cache" / "tmp" / "pptx_previews"

EMU_PER_IN = 914400.0
SCALE = 120  # 120 px/in -> 1600x900
FOOTER_SAFE_BOTTOM_IN = 6.90
OVERLAP_TOL_IN = 0.02


def _load_font(size: int, bold: bool = False, mono: bool = False):
    if mono:
        candidates = [
            "/usr/share/fonts/liberation/LiberationMono-Bold.ttf" if bold else "/usr/share/fonts/liberation/LiberationMono-Regular.ttf",
            "/usr/share/fonts/TTF/DejaVuSansMono-Bold.ttf" if bold else "/usr/share/fonts/TTF/DejaVuSansMono.ttf",
        ]
    else:
        candidates = [
            "/usr/share/fonts/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/liberation/LiberationSans-Regular.ttf",
            "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/TTF/DejaVuSans.ttf",
        ]
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, max(1, size))
    return ImageFont.load_default()


def _wrap_text(text: str, font, max_w_px: float) -> List[str]:
    """Word-wraps text inside max_w_px respecting explicit newlines."""
    lines: List[str] = []
    max_w_px = max(10.0, max_w_px)
    for raw_line in text.split("\n"):
        if not raw_line:
            lines.append("")
            continue
        words = raw_line.split(" ")
        cur = ""
        for word in words:
            candidate = word if not cur else f"{cur} {word}"
            if font.getlength(candidate) <= max_w_px:
                cur = candidate
            else:
                if cur:
                    lines.append(cur)
                if font.getlength(word) <= max_w_px:
                    cur = word
                else:
                    # Hard-break unusually long tokens (e.g. LEEF pipes / URLs)
                    chunk = ""
                    for ch in word:
                        if chunk and font.getlength(chunk + ch) > max_w_px:
                            lines.append(chunk)
                            chunk = ch
                        else:
                            chunk += ch
                    cur = chunk
        if cur:
            lines.append(cur)
    return lines if lines else [""]


def _color_hex(rgb_obj, default: str = "#111111") -> str:
    try:
        if rgb_obj is not None and rgb_obj.type is not None:
            return f"#{rgb_obj.rgb}"
    except Exception:
        pass
    return default


def _boxes_overlap(a: Tuple[float, float, float, float], b: Tuple[float, float, float, float], tol: float = OVERLAP_TOL_IN) -> bool:
    al, at, ar, ab = a
    bl, bt, br, bb = b
    x_overlap = min(ar, br) - max(al, bl)
    y_overlap = min(ab, bb) - max(at, bt)
    return x_overlap > tol and y_overlap > tol


def verify_and_render(input_path: Path = PPTX_PATH) -> None:
    prs = Presentation(str(input_path))
    sw = prs.slide_width / EMU_PER_IN
    sh = prs.slide_height / EMU_PER_IN
    assert len(prs.slides) == 15, f"Expected 15 slides, got {len(prs.slides)}"
    assert abs(sw - 13.333) < 0.02 and abs(sh - 7.5) < 0.02, f"Unexpected size: {sw}x{sh}"

    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    issues: List[str] = []

    for idx, slide in enumerate(prs.slides, start=1):
        notes_text = slide.notes_slide.notes_text_frame.text.strip() if slide.has_notes_slide else ""
        if not notes_text:
            issues.append(f"Slide {idx}: missing speaker notes")

        canvas = Image.new("RGB", (int(round(sw * SCALE)), int(round(sh * SCALE))), "white")
        draw = ImageDraw.Draw(canvas)

        # (name, (l, t, r, real_b)) for pairwise overlap detection
        bboxes: List[Tuple[str, Tuple[float, float, float, float]]] = []

        for shape in slide.shapes:
            l = shape.left / EMU_PER_IN
            t = shape.top / EMU_PER_IN
            w = shape.width / EMU_PER_IN
            h = shape.height / EMU_PER_IN
            r = l + w
            b = t + h
            real_b = b
            is_footer = t >= 6.94

            if l < 0.15 or t < 0.15 or r > sw - 0.15 or b > sh - 0.15:
                issues.append(f"Slide {idx}: shape '{shape.name}' near/outside edge ({l:.2f},{t:.2f},{r:.2f},{b:.2f})")

            if shape.shape_type == 13:  # PICTURE
                blob = shape.image.blob
                im = Image.open(io.BytesIO(blob)).convert("RGBA")
                nat_ratio = im.size[0] / im.size[1]
                cur_ratio = w / h
                if abs(nat_ratio - cur_ratio) / nat_ratio > 0.015:
                    issues.append(f"Slide {idx}: picture aspect distortion {nat_ratio:.3f} vs {cur_ratio:.3f}")
                resized = im.resize((max(1, int(round(w * SCALE))), max(1, int(round(h * SCALE)))), Image.Resampling.LANCZOS)
                canvas.paste(resized, (int(round(l * SCALE)), int(round(t * SCALE))), resized)

            elif shape.has_table:
                tbl = shape.table
                cy = t * SCALE
                col_ws_in = [c.width / EMU_PER_IN for c in tbl.columns]
                col_ws_px = [cw * SCALE for cw in col_ws_in]

                for ri, row in enumerate(tbl.rows):
                    nom_rh_in = row.height / EMU_PER_IN
                    nom_rh_px = nom_rh_in * SCALE

                    # First pass: wrap every cell to compute true rendered row height
                    cell_layouts = []
                    actual_rh_px = nom_rh_px
                    for ci, cell in enumerate(row.cells):
                        ml = (cell.margin_left / EMU_PER_IN) if cell.margin_left is not None else 0.08
                        mr = (cell.margin_right / EMU_PER_IN) if cell.margin_right is not None else 0.08
                        mt = (cell.margin_top / EMU_PER_IN) if cell.margin_top is not None else 0.04
                        mb = (cell.margin_bottom / EMU_PER_IN) if cell.margin_bottom is not None else 0.04

                        pt = 12.0
                        fbold = ri == 0
                        fmono = False
                        fcolor = "#111111"
                        for para in cell.text_frame.paragraphs:
                            for run in para.runs:
                                if run.font.size:
                                    pt = run.font.size.pt
                                    if pt < 11.5:
                                        issues.append(f"Slide {idx}: small table font {pt}pt")
                                if run.font.bold:
                                    fbold = True
                                if run.font.name and "mono" in run.font.name.lower():
                                    fmono = True
                                fcolor = _color_hex(run.font.color, fcolor)

                        fpx = max(10, int(round(pt * SCALE / 72.0)))
                        font = _load_font(fpx, bold=fbold, mono=fmono)
                        inner_w_px = max(12.0, col_ws_px[ci] - (ml + mr) * SCALE)
                        wrapped = _wrap_text(cell.text, font, inner_w_px)
                        line_h_px = fpx * 1.25
                        need_h_px = len(wrapped) * line_h_px + (mt + mb) * SCALE
                        if need_h_px > actual_rh_px:
                            actual_rh_px = need_h_px
                        cell_layouts.append((wrapped, font, line_h_px, fcolor, ml * SCALE, col_ws_px[ci]))

                    actual_rh_in = actual_rh_px / SCALE
                    if actual_rh_in > nom_rh_in * 1.15:
                        issues.append(
                            f"Slide {idx}: table row {ri} expands from nominal {nom_rh_in:.2f}in to {actual_rh_in:.2f}in"
                        )

                    # Second pass: render row with actual wrapped lines vertically centered
                    cx = l * SCALE
                    bg = "#efefef" if ri == 0 else ("#f9f9f9" if ri % 2 == 0 else "#ffffff")
                    for ci, (wrapped, font, line_h_px, fcolor, ml_px, cw_px) in enumerate(cell_layouts):
                        draw.rectangle([cx, cy, cx + cw_px, cy + actual_rh_px], fill=bg)
                        line_c = "#222222" if ri in (0, len(tbl.rows) - 1) else "#cccccc"
                        draw.line([cx, cy + actual_rh_px, cx + cw_px, cy + actual_rh_px], fill=line_c, width=1)
                        if ri == 0:
                            draw.line([cx, cy, cx + cw_px, cy], fill="#222222", width=2)
                        total_txt_h = len(wrapped) * line_h_px
                        ty = cy + (actual_rh_px - total_txt_h) / 2.0
                        for ln in wrapped:
                            draw.text((cx + ml_px, ty), ln, fill=fcolor, font=font)
                            ty += line_h_px
                        cx += cw_px
                    cy += actual_rh_px

                real_b = max(b, cy / SCALE)

            elif shape.has_text_frame and shape.text_frame.text.strip():
                tf = shape.text_frame
                ml = (tf.margin_left / EMU_PER_IN) if tf.margin_left is not None else 0.02
                mr = (tf.margin_right / EMU_PER_IN) if tf.margin_right is not None else 0.02
                mt = (tf.margin_top / EMU_PER_IN) if tf.margin_top is not None else 0.02
                mb = (tf.margin_bottom / EMU_PER_IN) if tf.margin_bottom is not None else 0.02
                inner_w_px = max(12.0, (w - ml - mr) * SCALE)
                y_cursor = (t + mt) * SCALE

                for para in tf.paragraphs:
                    line_txt = "".join(run.text for run in para.runs)
                    pt = 13.0
                    bold = False
                    mono = False
                    fcolor = "#111111"
                    for run in para.runs:
                        if run.font.size:
                            pt = run.font.size.pt
                            if pt < 11.5:
                                issues.append(f"Slide {idx}: small text font {pt}pt in '{line_txt[:25]}'")
                        if run.font.bold:
                            bold = True
                        if run.font.name and "mono" in run.font.name.lower():
                            mono = True
                        fcolor = _color_hex(run.font.color, fcolor)

                    fpx = max(11, int(round(pt * SCALE / 72.0)))
                    font = _load_font(fpx, bold=bold, mono=mono)
                    ls = para.line_spacing if isinstance(para.line_spacing, (int, float)) and para.line_spacing else 1.2
                    line_h_px = fpx * ls
                    wrapped = _wrap_text(line_txt, font, inner_w_px)

                    for ln in wrapped:
                        tw_px = font.getlength(ln)
                        if para.alignment == PP_ALIGN.CENTER:
                            tx = (l + ml) * SCALE + (inner_w_px - tw_px) / 2.0
                        elif para.alignment == PP_ALIGN.RIGHT:
                            tx = (r - mr) * SCALE - tw_px
                        else:
                            tx = (l + ml) * SCALE
                        draw.text((tx, y_cursor), ln, fill=fcolor, font=font)
                        y_cursor += line_h_px

                    space_after_pt = para.space_after.pt if para.space_after else 0.0
                    y_cursor += space_after_pt * SCALE / 72.0

                real_h_in = (y_cursor - t * SCALE) / SCALE + mb
                real_b = max(b, t + real_h_in)
                if real_h_in > h + 0.08:
                    issues.append(
                        f"Slide {idx}: textbox '{shape.name}' overflows height ({real_h_in:.2f}in needed vs {h:.2f}in box)"
                    )

            else:
                px = (int(round(l * SCALE)), int(round(t * SCALE)), int(round(r * SCALE)), int(round(b * SCALE)))
                draw.rectangle(px, fill="#222222")

            if not is_footer and real_b > FOOTER_SAFE_BOTTOM_IN:
                issues.append(
                    f"Slide {idx}: shape '{shape.name}' extends into footer zone (bottom={real_b:.2f}in > {FOOTER_SAFE_BOTTOM_IN:.2f}in)"
                )

            bboxes.append((shape.name, (l, t, r, real_b)))

        # Pairwise 2D overlap check across all shapes on the slide
        for i in range(len(bboxes)):
            na, ba = bboxes[i]
            for j in range(i + 1, len(bboxes)):
                nb, bb = bboxes[j]
                if _boxes_overlap(ba, bb):
                    issues.append(
                        f"Slide {idx}: OVERLAP between '{na}' ({ba[0]:.2f},{ba[1]:.2f},{ba[2]:.2f},{ba[3]:.2f}) "
                        f"and '{nb}' ({bb[0]:.2f},{bb[1]:.2f},{bb[2]:.2f},{bb[3]:.2f})"
                    )

        canvas.save(PREVIEW_DIR / f"slide_{idx:02d}.png")

    print(f"PPTX Verified: {len(prs.slides)} slides | size={sw:.3f}x{sh:.3f}in | issues={len(issues)}")
    for item in issues:
        print("  ISSUE:", item)
    if issues:
        raise SystemExit(1)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=PPTX_PATH)
    verify_and_render(parser.parse_args().input)
