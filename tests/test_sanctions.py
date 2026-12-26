"""Small synthetic extracts for the two upstream XML schemas."""

from xml.etree.ElementTree import ParseError

import pytest

from fincrime_mcp.sanctions import UN_URL, ofac, un

SDN = b"""<sdnList xmlns="urn:example:sdn">
  <publshInformation>
    <Publish_Date>06/07/2026</Publish_Date><Record_Count>1</Record_Count>
  </publshInformation>
  <sdnEntry>
    <uid>42</uid><lastName>Example Shipping</lastName><sdnType>Entity</sdnType>
    <programList><program>DEMO</program><program>TEST</program></programList>
    <akaList><aka><firstName>Example</firstName><lastName>Transport</lastName></aka></akaList>
  </sdnEntry>
</sdnList>"""

UN = """<CONSOLIDATED_LIST dateGenerated="2026-03-16T18:00:00Z">
  <INDIVIDUALS><INDIVIDUAL>
    <REFERENCE_NUMBER>EXi.1</REFERENCE_NUMBER><UN_LIST_TYPE>DEMO</UN_LIST_TYPE>
    <FIRST_NAME> Ada </FIRST_NAME><SECOND_NAME>Marie</SECOND_NAME><THIRD_NAME>Test</THIRD_NAME>
    <FOURTH_NAME>Muster</FOURTH_NAME><LISTED_ON>2020-03-01</LISTED_ON>
    <INDIVIDUAL_ALIAS><ALIAS_NAME>A. Muster</ALIAS_NAME></INDIVIDUAL_ALIAS>
    <NAME_ORIGINAL_SCRIPT>Тест</NAME_ORIGINAL_SCRIPT>
  </INDIVIDUAL></INDIVIDUALS>
  <ENTITIES><ENTITY>
    <REFERENCE_NUMBER>EXe.2</REFERENCE_NUMBER><UN_LIST_TYPE>DEMO</UN_LIST_TYPE>
    <FIRST_NAME>Beispiel GmbH</FIRST_NAME>
    <ENTITY_ALIAS><ALIAS_NAME>Beispiel &amp; Co</ALIAS_NAME></ENTITY_ALIAS>
  </ENTITY></ENTITIES>
</CONSOLIDATED_LIST>""".encode()


def test_ofac_namespaces_aliases_and_provenance():
    [row] = ofac(SDN)
    assert row == {
        "title": "Example Shipping",
        "aliases": ["Example Transport"],
        "id": "42",
        "type": "Entity",
        "programs": ["DEMO", "TEST"],
        "as_of": "2026-06-07",
        "source": "OFAC SDN",
        "url": "https://sanctionssearch.ofac.treas.gov/Details.aspx?id=42",
    }


def test_un_lists_distinguish_publication_and_listing_dates():
    person, company = un(UN)
    assert person["as_of"] == company["as_of"] == "2026-03-16"
    assert person["listed_on"] == "2020-03-01"
    assert person["title"] == "Ada Marie Test Muster"
    assert person["aliases"] == ["A. Muster", "Тест"]
    assert company["id"] == "EXe.2"
    assert company["type"] == "Entity"
    assert company["aliases"] == ["Beispiel & Co"]
    assert company["url"] == person["url"] == UN_URL


@pytest.mark.parametrize(
    ("parse", "payload"),
    [
        (ofac, SDN.replace(b">1</Record_Count>", b">2</Record_Count>")),
        (ofac, SDN.replace(b"42", b"invalid")),
        (ofac, SDN.replace(b"Example Shipping", b"")),
        (ofac, SDN.removesuffix(b"</sdnList>")),
        (ofac, b"<!DOCTYPE sdnList>" + SDN),
        (un, UN.replace(b"ENTITIES", b"EMPTY")),
        (un, UN.replace(b"EXi.1", b"")),
        (un, UN.replace(b"2026-03-16", b"2026-02-31")),
        (un, b"<!DOCTYPE CONSOLIDATED_LIST>" + UN),
    ],
)
def test_incomplete_or_invalid_xml_rejected(parse, payload):
    with pytest.raises((ValueError, ParseError)):
        parse(payload)
