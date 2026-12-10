"""Shared (all members): the technical report is assembled correctly from the docs."""

from __future__ import annotations

from scripts.build_report import _arrange_html, _figures, _renumber_tables, assemble, todos


def test_report_assembly_replaces_figures_renumbers_tables_and_places_toc() -> None:
    """The report is built from the docs: figures, table numbers and the TOC position."""
    md = "*Figure 1. Overview (`docs/diagrams/fig1_architecture.svg`).*\n\n```mermaid\nA-->B\n```\n"
    out = _figures(md)
    assert "```mermaid" not in out and "](../diagrams/fig1_architecture.png)" in out
    assert _renumber_tables("*Table 9. A.*\n\n*Table 2: B*") == "*Table 1. A.*\n\n*Table 2. B*"

    html = (
        '<nav id="TOC">toc</nav><h1 class="unnumbered" id="c">Cover</h1>'
        '<h1 data-number="1" id="p">Problem</h1><p><em>Table 1. X</em></p>'
    )
    arranged = _arrange_html(html)
    assert arranged.index("Cover") < arranged.index('<nav id="TOC">') < arranged.index("Problem")
    assert '<p class="caption"><em>Table 1.' in arranged
    assert _arrange_html("<p>no toc</p>") == "<p>no toc</p>"

    report = assemble()
    assert "```mermaid" not in report and "docs/diagrams/fig" in report  # captions kept
    assert all(t.startswith("[TODO:") for t in todos(report))
