"""Answer export — real PDF bytes for the action bar's Export PDF."""

from __future__ import annotations

from typing import Any

from fpdf import FPDF


def _latin1(text: str) -> str:
    # Core PDF fonts are latin-1 only; replacing (not raising) keeps export
    # working for any answer content without bundling a unicode font.
    return text.encode("latin-1", "replace").decode("latin-1")


def answer_pdf(query: str, content: str, sources: list[dict[str, Any]]) -> bytes:
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=18)
    pdf.add_page()
    pdf.set_font("helvetica", style="B", size=16)
    pdf.multi_cell(0, 8, _latin1(query), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)
    pdf.set_font("helvetica", size=11)
    pdf.multi_cell(0, 6, _latin1(content), new_x="LMARGIN", new_y="NEXT")
    if sources:
        pdf.ln(4)
        pdf.set_font("helvetica", style="B", size=13)
        pdf.multi_cell(0, 8, "Sources", new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("helvetica", size=10)
        for s in sources:
            pdf.multi_cell(
                0,
                5.5,
                _latin1(f"[{s.get('index')}] {s.get('title')} - {s.get('url')}"),
                new_x="LMARGIN",
                new_y="NEXT",
            )
    return bytes(pdf.output())
