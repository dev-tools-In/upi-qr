from decimal import Decimal

import pytest

from upi_qr import UPIError, UPIPayment, is_valid_upi_id, parse_upi_link


def test_minimal_link():
    assert UPIPayment("shop@upi").link == "upi://pay?pa=shop@upi&cu=INR"


def test_spaces_are_percent_encoded_not_plus():
    link = UPIPayment("shop@upi", name="Asha Stores", note="Order 12").link
    assert link == "upi://pay?pa=shop@upi&pn=Asha%20Stores&tn=Order%2012&cu=INR"


def test_reserved_characters_cannot_inject_parameters():
    link = UPIPayment("shop@upi", name="A&B=C#D+E&am=1", amount=5).link
    assert "pn=A%26B%3DC%23D%2BE%26am%3D1" in link
    assert link.count("&am=") == 1


def test_unicode_name():
    assert "pn=%E0%A4%86%E0%A4%B6%E0%A4%BE" in UPIPayment("shop@upi", name="आशा").link


@pytest.mark.parametrize(
    ("amount", "expected"),
    [(499, "499.00"), ("499.5", "499.50"), (Decimal("0.01"), "0.01"), (10.1, "10.10"), ("1E+3", "1000.00")],
)
def test_amount_is_written_with_two_decimals(amount, expected):
    payment = UPIPayment("shop@upi", amount=amount)
    assert isinstance(payment.amount, Decimal)
    assert f"&am={expected}&" in payment.link


@pytest.mark.parametrize("amount", [0, -1, "1.005", 0.1 + 0.2, "abc", "", "1,000", "NaN", "Infinity", True])
def test_bad_amounts_are_rejected(amount):
    with pytest.raises(UPIError, match="amount"):
        UPIPayment("shop@upi", amount=amount)


def test_all_parameters_in_specification_order():
    payment = UPIPayment(
        "shop@upi",
        name="Shop",
        merchant_code="5411",
        transaction_id="T1",
        reference="R1",
        note="N",
        amount=10,
        min_amount=5,
        url="https://shop.example/b?id=1",
        mode="01",
        org_id="000000",
        extra={"mid": "1234"},
    )
    assert payment.link == (
        "upi://pay?pa=shop@upi&pn=Shop&mc=5411&tid=T1&tr=R1&tn=N&am=10.00&mam=5.00&cu=INR"
        "&url=https%3A%2F%2Fshop.example%2Fb%3Fid%3D1&mode=01&orgid=000000&mid=1234"
    )


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("merchant_code", "54"),
        ("mode", "1"),
        ("org_id", "12"),
        ("url", "javascript:alert(1)"),
        ("name", "a\nb"),
        ("merchant_code", "५४११"),
    ],
)
def test_bad_fields_are_rejected_by_name(field, value):
    with pytest.raises(UPIError, match=field):
        UPIPayment("shop@upi", **{field: value})


def test_note_longer_than_80_characters_is_not_written():
    assert "tn=" + "x" * 80 in UPIPayment("shop@upi", note="x" * 80).link
    with pytest.raises(UPIError, match="note"):
        _ = UPIPayment("shop@upi", note="x" * 81).link


def test_min_amount_cannot_exceed_amount():
    with pytest.raises(UPIError, match="min_amount"):
        UPIPayment("shop@upi", amount=5, min_amount=6)


@pytest.mark.parametrize("key", ["pa", "am", "sign", "PA", "a b", ""])
def test_extra_cannot_replace_known_parameters_or_be_malformed(key):
    with pytest.raises(UPIError, match="extra"):
        UPIPayment("shop@upi", extra={key: "1"})


@pytest.mark.parametrize("upi_id", ["shop@upi", "9876543210@ybl", "a.b-c_d@okhdfcbank", "x1@axis2"])
def test_valid_upi_ids(upi_id):
    assert is_valid_upi_id(upi_id)


@pytest.mark.parametrize(
    "upi_id",
    ["", "shop", "@upi", "shop@", "a b@upi", "a@b@c", "a@b\n", " shop@upi", "shop@upi&am=1", None],
)
def test_invalid_upi_ids(upi_id):
    assert not is_valid_upi_id(upi_id)
    with pytest.raises(UPIError, match="UPI ID"):
        UPIPayment(upi_id)


@pytest.mark.parametrize("name", ["दुकानदार्\u200dया", "ಆರ್\u200cಕೆ"])
def test_joiners_used_by_indian_scripts_are_text(name):
    payment = UPIPayment("shop@upi", name=name)
    assert parse_upi_link(payment.link).name == name


@pytest.mark.parametrize("name", ["\u200d", "a\u202eb", "a\u200bb"])
def test_other_invisible_characters_are_still_rejected(name):
    with pytest.raises(UPIError, match="name"):
        UPIPayment("shop@upi", name=name)


def test_extra_names_that_differ_only_in_case_are_rejected():
    with pytest.raises(UPIError, match="'MID' more than once"):
        UPIPayment("shop@upi", extra={"mid": "1", "MID": "2"})


@pytest.mark.parametrize("extra", [None, "mid", [("mid", "1")]])
def test_extra_must_be_a_mapping(extra):
    with pytest.raises(UPIError, match="extra"):
        UPIPayment("shop@upi", extra=extra)


def test_an_integer_too_long_to_print_is_a_bad_amount():
    with pytest.raises(UPIError, match="amount"):
        UPIPayment("shop@upi", amount=10**5000)
