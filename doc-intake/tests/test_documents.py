"""The fixed set as the backend sees it (design task T-04; `documents`).

R-001: "Given a request that names a document id outside the fixed set, when
it arrives, then it is refused and no model is called."
"""

import base64

import pytest

from doc_intake import documents


def test_r001_every_document_of_the_fixed_set_is_known():
    ids = documents.ids()
    assert len(ids) == 18
    assert ids[0] == "inv-001"
    for document_id in ids:
        assert documents.get(document_id).id == document_id


@pytest.mark.parametrize("document_id", ["inv-019", "inv-01", "../SPEC", "", "INV-001"])
def test_r001_an_id_outside_the_fixed_set_is_refused(document_id):
    with pytest.raises(documents.UnknownDocument):
        documents.get(document_id)


def test_r001_a_document_has_one_page_image_as_a_data_address():
    pdf = documents.get("inv-001")
    scan = documents.get("inv-004")
    assert [a[:22] for a in pdf.page_addresses()] == ["data:image/png;base64,"]
    assert [a[:23] for a in scan.page_addresses()] == ["data:image/jpeg;base64,"]
    # The address holds the committed page exactly.
    encoded = scan.page_addresses()[0].split(",", 1)[1]
    assert base64.b64decode(encoded) == scan.pages[0].read_bytes()


def test_r001_the_page_is_the_image_not_the_pdf():
    # ADR-0001: every page is read as an image, a PDF included.
    pdf = documents.get("inv-001")
    assert [p.name for p in pdf.pages] == ["inv-001-p1.png"]
    assert pdf.form == "pdf"
