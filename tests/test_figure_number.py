import importlib.util
from pathlib import Path

import pytest

_path = Path(__file__).parent.parent / "docs" / "userguide" / "figure_number.py"
_spec = importlib.util.spec_from_file_location("figure_number", _path)
figure_number = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(figure_number)


def test_figures_number_requires_keyword_arguments():
    with pytest.raises(TypeError):
        figure_number.figures_number("", "1", {})  # type: ignore[misc]


def test_figures_number_labels_in_page_order():
    content = (
        "<figure><img/><figcaption>First.</figcaption></figure>\n"
        "text\n"
        "<figure><img/><figcaption>Second.</figcaption></figure>"
    )
    numbered = figure_number.figures_number(content=content, section="9.2", labels={})
    assert '<figure id="figure-9.2-1">' in numbered
    assert "<strong>Figure 9.2-1:</strong> First." in numbered
    assert '<figure id="figure-9.2-2">' in numbered
    assert "<strong>Figure 9.2-2:</strong> Second." in numbered


def test_figures_number_replaces_hand_written_label():
    content = (
        '<figure class="figure-box">\n    <img/>\n    <figcaption>\n'
        "        Figure:  Illustration.\n    </figcaption>\n</figure>"
    )
    numbered = figure_number.figures_number(content=content, section="2.1", labels={})
    assert '<figure class="figure-box" id="figure-2.1-1">' in numbered
    assert "<strong>Figure 2.1-1:</strong> Illustration." in numbered
    assert "Figure:" not in numbered


def test_figures_number_keeps_existing_id():
    content = '<figure id="custom"><figcaption>A.</figcaption></figure>'
    numbered = figure_number.figures_number(content=content, section="3", labels={})
    assert numbered.count("id=") == 1
    assert '<figure id="custom">' in numbered
    assert "<strong>Figure 3-1:</strong> A." in numbered


def test_figures_number_counts_two_image_figure_once():
    content = (
        "<figure><div><img/><img/></div><figcaption>Pair.</figcaption></figure>"
        "<figure><img/><figcaption>Next.</figcaption></figure>"
    )
    numbered = figure_number.figures_number(content=content, section="10", labels={})
    assert "<strong>Figure 10-1:</strong> Pair." in numbered
    assert "<strong>Figure 10-2:</strong> Next." in numbered


def _chapter(*, number, content, sub_items=()):
    return {
        "Chapter": {
            "number": number,
            "content": content,
            "sub_items": list(sub_items),
        }
    }


def test_sections_number_walks_sub_chapters_and_skips_unnumbered():
    figure = "<figure><figcaption>X.</figcaption></figure>"
    sections = [
        _chapter(
            number=[9],
            content=figure,
            sub_items=[_chapter(number=[9, 2], content=figure)],
        ),
        "Separator",
        _chapter(number=None, content=figure),
    ]
    figure_number.sections_number(sections=sections)
    assert "Figure 9-1" in sections[0]["Chapter"]["content"]
    sub = sections[0]["Chapter"]["sub_items"][0]["Chapter"]["content"]
    assert "Figure 9.2-1" in sub
    assert "<strong>" not in sections[2]["Chapter"]["content"]


def test_figures_number_records_labels_by_id():
    content = (
        '<figure id="fig-a"><figcaption>A.</figcaption></figure>'
        "<figure><figcaption>B.</figcaption></figure>"
    )
    labels = {}
    figure_number.figures_number(content=content, section="2", labels=labels)
    assert labels == {"fig-a": "2-1", "figure-2-2": "2-2"}


def test_references_resolve_same_page_and_cross_page():
    labels = {"fig-a": "2-3", "fig-b": "9.3-1"}
    content = "in [Figure](#fig-a) and [Figure](./kernel_warping.md#fig-b)."
    resolved = figure_number.references_resolve(
        content=content, labels=labels, path="p.md"
    )
    assert resolved == (
        "in [Figure 2-3](#fig-a) and [Figure 9.3-1](./kernel_warping.md#fig-b)."
    )


def test_references_resolve_leaves_other_links_alone():
    content = "[figure](#fig-a) [Figures](#fig-a) [Figure 2-3](#fig-a)"
    resolved = figure_number.references_resolve(
        content=content, labels={"fig-a": "2-3"}, path="p.md"
    )
    assert resolved == content


def test_references_resolve_warns_on_unknown_id(capsys):
    content = "see [Figure](#missing)"
    resolved = figure_number.references_resolve(content=content, labels={}, path="p.md")
    assert resolved == content
    assert "p.md" in capsys.readouterr().err


def test_sections_number_resolves_reference_to_a_later_page():
    sections = [
        _chapter(number=[1], content="see [Figure](./two.md#fig-late)."),
        _chapter(
            number=[2],
            content='<figure id="fig-late"><figcaption>L.</figcaption></figure>',
        ),
    ]
    figure_number.sections_number(sections=sections)
    assert "[Figure 2-1](./two.md#fig-late)" in sections[0]["Chapter"]["content"]


def test_references_resolve_html_anchor_inside_caption():
    content = '<figcaption>see <a href="#fig-a">Figure</a>.</figcaption>'
    resolved = figure_number.references_resolve(
        content=content, labels={"fig-a": "8.1-5"}, path="p.md"
    )
    assert resolved == '<figcaption>see <a href="#fig-a">Figure 8.1-5</a>.</figcaption>'


def test_equations_number_requires_keyword_arguments():
    with pytest.raises(TypeError):
        figure_number.equations_number("", "1", {})  # type: ignore[misc]


def test_equations_number_tags_labeled_blocks_in_page_order():
    content = (
        "$$\na = 1 \\label{eq-a}\n$$\n\n$$\nb = 2\n$$\n\n$$\nc = 3 \\label{eq-c}\n$$"
    )
    labels = {}
    numbered = figure_number.equations_number(
        content=content, section="9.4", labels=labels
    )
    assert '<span id="eq-a"></span>\n\n$$\na = 1 \\tag{9.4-1}\n$$' in numbered
    assert "$$\nb = 2\n$$" in numbered
    assert '<span id="eq-c"></span>\n\n$$\nc = 3 \\tag{9.4-2}\n$$' in numbered
    assert "\\label" not in numbered
    assert labels == {"eq-a": "9.4-1", "eq-c": "9.4-2"}


def test_equations_number_counts_separately_from_figures():
    sections = [
        _chapter(
            number=[2],
            content=(
                "<figure><figcaption>F.</figcaption></figure>\n\n$$x \\label{eq-x}$$"
            ),
        )
    ]
    figure_number.sections_number(sections=sections)
    content = sections[0]["Chapter"]["content"]
    assert "Figure 2-1" in content
    assert "\\tag{2-1}" in content


def test_references_resolve_equation_links():
    labels = {"eq-a": "9.4-3"}
    content = 'see [Equation](#eq-a) and <a href="#eq-a">Equation</a>.'
    resolved = figure_number.references_resolve(
        content=content, labels=labels, path="p.md"
    )
    assert resolved == (
        'see [Equation 9.4-3](#eq-a) and <a href="#eq-a">Equation 9.4-3</a>.'
    )


def test_tables_number_requires_keyword_arguments():
    with pytest.raises(TypeError):
        figure_number.tables_number("", "1", {})  # type: ignore[misc]


def test_tables_number_labels_in_page_order():
    content = (
        "Table: First.\n\n| a |\n|---|\n| 1 |\n\nTable: Second.\n\n| b |\n|---|\n| 2 |"
    )
    numbered = figure_number.tables_number(content=content, section="9.4", labels={})
    assert '<div class="table-caption" id="table-9.4-1">' in numbered
    assert "**Table 9.4-1:** First." in numbered
    assert '<div class="table-caption" id="table-9.4-2">' in numbered
    assert "**Table 9.4-2:** Second." in numbered
    assert "Table:" not in numbered


def test_tables_number_caption_is_separate_markdown_block():
    numbered = figure_number.tables_number(
        content="Table: Uses `code`.\n| a |", section="3", labels={}
    )
    assert numbered == (
        '<div class="table-caption" id="table-3-1">\n\n'
        "**Table 3-1:** Uses `code`.\n\n</div>\n\n| a |"
    )


def test_tables_number_uses_given_id_and_records_label():
    labels = {}
    numbered = figure_number.tables_number(
        content="Table: Rates by width. {#tab-rates}", section="9.4", labels=labels
    )
    assert '<div class="table-caption" id="tab-rates">' in numbered
    assert "**Table 9.4-1:** Rates by width.\n" in numbered
    assert "{#" not in numbered
    assert labels == {"tab-rates": "9.4-1"}


def test_tables_number_skips_fenced_code():
    content = "```markdown\nTable: Example.\n```\n\nTable: Real."
    numbered = figure_number.tables_number(content=content, section="14", labels={})
    assert "```markdown\nTable: Example.\n```" in numbered
    assert "**Table 14-1:** Real." in numbered
    assert "Table 14-2" not in numbered


def test_tables_number_ignores_table_word_mid_line():
    content = "See Table: not a caption.\n | Table: neither."
    numbered = figure_number.tables_number(content=content, section="1", labels={})
    assert numbered == content


def test_tables_count_separately_from_figures_and_equations():
    sections = [
        _chapter(
            number=[2],
            content=(
                "<figure><figcaption>F.</figcaption></figure>\n\n"
                "$$x \\label{eq-x}$$\n\nTable: T.\n\n| a |"
            ),
        )
    ]
    figure_number.sections_number(sections=sections)
    content = sections[0]["Chapter"]["content"]
    assert "Figure 2-1" in content
    assert "\\tag{2-1}" in content
    assert "**Table 2-1:** T." in content


def test_references_resolve_table_links_across_pages():
    sections = [
        _chapter(number=[1], content="see [Table](../b.md#tab-late)."),
        _chapter(number=[2], content="Table: Late. {#tab-late}\n\n| a |"),
    ]
    figure_number.sections_number(sections=sections)
    assert sections[0]["Chapter"]["content"] == "see [Table 2-1](../b.md#tab-late)."
    resolved = figure_number.references_resolve(
        content='<a href="#tab-late">Table</a>', labels={"tab-late": "2-1"}, path="p"
    )
    assert resolved == '<a href="#tab-late">Table 2-1</a>'
