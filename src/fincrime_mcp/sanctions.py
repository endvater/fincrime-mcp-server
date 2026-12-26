"""Parse the two official XML formats. Retain only fields used to identify leads."""

from datetime import date, datetime
from io import BytesIO

from defusedxml import ElementTree as ET

OFAC_URL = "https://sanctionslistservice.ofac.treas.gov/api/PublicationPreview/exports/SDN.XML"
UN_URL = "https://scsanctions.un.org/resources/xml/en/consolidated.xml"


def _name(node, fields):
    return " ".join(s for field in fields if (s := node.findtext(field, "").strip()))


def ofac(data: bytes) -> list[dict]:
    def name(node):
        return _name(node, ("firstName", "lastName"))

    rows = []
    published = expected = None
    for _, node in ET.iterparse(BytesIO(data), forbid_dtd=True):
        node.tag = node.tag.rsplit("}", 1)[-1]
        if node.tag == "publshInformation":  # spelling in the official schema
            published = datetime.strptime(node.findtext("Publish_Date", ""), "%m/%d/%Y").date()
            expected = int(node.findtext("Record_Count", ""))
        if node.tag != "sdnEntry":
            continue
        uid = node.findtext("uid", "")
        if not (published and uid.isdigit() and name(node)):
            raise ValueError("Incomplete OFAC entry")
        rows.append(
            {
                "title": name(node),
                "aliases": [name(a) for a in node.findall("akaList/aka") if name(a)],
                "source": "OFAC SDN",
                "url": f"https://sanctionssearch.ofac.treas.gov/Details.aspx?id={uid}",
                "as_of": published.isoformat(),
                "id": uid,
                "type": node.findtext("sdnType"),
                "programs": [p.text for p in node.findall("programList/program") if p.text],
            }
        )
        node.clear()
    if not rows or len(rows) != expected:
        raise ValueError("OFAC record count mismatch")
    return rows


def un(data: bytes) -> list[dict]:
    root = ET.fromstring(data, forbid_dtd=True)
    published = date.fromisoformat(root.get("dateGenerated", "")[:10])
    rows = []
    for kind, section in (("INDIVIDUAL", "INDIVIDUALS"), ("ENTITY", "ENTITIES")):
        entries = root.findall(f"{section}/{kind}")
        if not entries:
            raise ValueError("Missing UN list section")
        for entry in entries:
            title = _name(entry, ("FIRST_NAME", "SECOND_NAME", "THIRD_NAME", "FOURTH_NAME"))
            reference = entry.findtext("REFERENCE_NUMBER")
            if not (title and reference):
                raise ValueError("Incomplete UN entry")
            names = entry.findall(f"{kind}_ALIAS/ALIAS_NAME") + entry.findall(
                "NAME_ORIGINAL_SCRIPT"
            )
            rows.append(
                {
                    "title": title,
                    "aliases": [
                        item.text.strip() for item in names if item.text and item.text.strip()
                    ],
                    "source": "UN Security Council",
                    "url": UN_URL,
                    "as_of": published.isoformat(),
                    "id": reference,
                    "listed_on": entry.findtext("LISTED_ON"),
                    "type": kind.title(),
                    "programs": [entry.findtext("UN_LIST_TYPE")],
                }
            )
    return rows
