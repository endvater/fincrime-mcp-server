"""Minimal offline fixtures model public metadata using fictional subjects."""

import pytest

from fincrime_mcp.alerts import enforcement, fraud

FCA = b"""<rss><channel><item>
  <title>Demo &amp; Co (clone of authorised firm)</title>
  <link>https://www.fca.org.uk/news/warnings/demo</link>
  <description>
    &lt;warned_type&gt;Clone&lt;/warned_type&gt;
    Website: &lt;warned&gt;https://Lookalike.example/start&lt;/warned&gt;
    &lt;warned&gt;app.lookalike.example&lt;/warned&gt;
    &lt;authorized domain="genuine.example"&gt;genuine.example&lt;/authorized&gt;
  </description>
  <pubDate>Thursday, December 24, 2026 - 10:00</pubDate>
</item></channel></rss>"""

FINCEN = b"""<table id=enforcement-actions-table><tbody><tr>
  <td class=views-field-title><a href=/system/files/demo.pdf>Demo Bank</a></td>
  <td><time datetime=2026-03-06T12:00:00Z>03/06/2026</time></td>
  <td class=views-field-field-matter-no>DEMO-01</td>
  <td class=views-field-field-tags-financial-institution>Depository Institutions</td>
</tr></tbody></table>"""


def test_clone_notice_excludes_the_genuine_firms_domain():
    [warning] = fraud(FCA)
    assert warning == {
        "title": "Demo & Co (clone of authorised firm)",
        "source": "FCA",
        "url": "https://www.fca.org.uk/news/warnings/demo",
        "as_of": "2026-12-24",
        "warning_type": "Clone",
        "domains": ["app.lookalike.example", "lookalike.example"],
    }


def test_fca_missing_optional_fields():
    [warning] = fraud(b"""<rss><channel><item>
        <title>Demo</title><link>/news/warnings/demo</link>
    </item></channel></rss>""")
    assert warning["as_of"] is None
    assert warning["domains"] == []


def test_fincen_metadata_and_document_link():
    [action] = enforcement(FINCEN)
    assert action == {
        "title": "Demo Bank",
        "source": "FinCEN",
        "url": "https://www.fincen.gov/system/files/demo.pdf",
        "as_of": "2026-03-06",
        "matter_number": "DEMO-01",
        "institution_type": "Depository Institutions",
    }


@pytest.mark.parametrize(
    ("parse", "payload"),
    [
        (fraud, b"<rss><channel/></rss>"),
        (fraud, b"<rss>"),
        (fraud, b"<!DOCTYPE rss>" + FCA),
        (fraud, FCA.replace(b"www.fca.org.uk", b"untrusted.example")),
        (fraud, FCA.replace(b"/news/warnings/", b"/news/press-releases/")),
        (enforcement, b"<html>Access denied</html>"),
        (enforcement, FINCEN.removesuffix(b"</table>")),
        (enforcement, FINCEN.replace(b"/system/", b"//untrusted.example/system/")),
        (enforcement, FINCEN.replace(b"datetime=", b"other=")),
    ],
)
def test_invalid_sources_do_not_produce_clean_results(parse, payload):
    with pytest.raises(ValueError):
        parse(payload)
