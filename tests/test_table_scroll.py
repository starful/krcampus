from app.content_service import render_markdown


def test_markdown_tables_scroll_inside_their_own_box():
    html = render_markdown("| A | B |\n| :-- | :-- |\n| 1 | 2 |\n\ntext\n\n| C |\n| :-- |\n| 3 |\n")
    assert html.count('<div class="table-scroll"><table>') == 2
    assert html.count("</table></div>") == 2


def test_text_without_tables_is_unchanged():
    assert "table-scroll" not in render_markdown("plain text")
