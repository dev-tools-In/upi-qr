from decimal import Decimal

import pytest

from upi_qr import UPIError, UPIPayment, parse_upi_link

# Signed example from NPCI UPI Linking Specifications 1.6, section 1.3.
SIGNATURE = (
    "gynybu6K6ozUrHSySDhBK6rfiRE+VBMLnsxs3d7B/ddeGu43M6sxaY33ZVE4Utc4E1kbCcjgYhfJCUeYLdFp/UKckByYang6C99L"
    "337zp4/2mfYyEVg2E+6+G9Y3+RaGYA2iz9cQU43+O0esOuDcc5crmQOLoD+X22D21Dl5IKI="
)
NPCI_EXAMPLE = (
    "upi://pay?pa=bivek@npci&pn=bivek%20rath&mc=9999&tid=cxnkjcnkjdfdvjndkjfvn&tr=4894398cndhcd23"
    "&tn=Pay%20to%20mystar%20store&am=10&mam=null&cu=INR&url=https://mystar.com&mode=05&orgid=000000"
    "&mid=1234&msid=3432&mtid=1212&sign=" + SIGNATURE
)


def test_npci_example():
    payment = parse_upi_link(NPCI_EXAMPLE)
    assert payment.upi_id == "bivek@npci"
    assert payment.name == "bivek rath"
    assert payment.amount == Decimal(10)
    assert payment.min_amount is None
    assert payment.note == "Pay to mystar store"
    assert payment.url == "https://mystar.com"
    assert payment.extra == {"mid": "1234", "msid": "3432", "mtid": "1212"}
    assert payment.signature == SIGNATURE


def test_signature_is_not_copied_into_a_new_link():
    assert "sign=" not in parse_upi_link(NPCI_EXAMPLE).link


def test_round_trip():
    payment = UPIPayment("shop@upi", name="A & B + C", amount="1.50", note="50% off", extra={"mid": "x y"})
    assert parse_upi_link(payment.link) == payment


def test_reads_plus_as_space_from_urlencode_links():
    assert parse_upi_link("upi://pay?pa=shop%40upi&pn=Asha+Stores").name == "Asha Stores"


def test_scheme_and_parameter_names_ignore_case_and_currency_defaults_to_inr():
    payment = parse_upi_link("UPI://PAY?PA=shop@upi&AM=5")
    assert (payment.upi_id, payment.amount) == ("shop@upi", Decimal(5))


def test_empty_and_null_values_are_absent():
    payment = parse_upi_link("upi://pay?pa=shop@upi&pn=&am=null&tn=Null&mid=")
    assert (payment.name, payment.amount, payment.note, payment.extra) == (None, None, None, {})


@pytest.mark.parametrize(
    ("link", "message"),
    [
        ("https://example.com/pay?pa=shop@upi", "upi://pay"),
        ("upi://mandate?pa=shop@upi", "upi://pay"),
        ("upi://pay", "UPI ID"),
        ("upi://pay?pn=Shop", "UPI ID"),
        ("upi://pay?pa=shop@upi&pa=thief@upi", "more than once"),
        ("upi://pay?pa=shop@upi&PA=thief@upi", "more than once"),
        ("upi://pay?pa=shop@upi&cu=USD", "INR"),
        ("upi://pay?pa=shop@upi&am=ten", "amount"),
        ("upi://pay?pa=shop@upi&pn=%FF", "UTF-8"),
        (None, "upi://pay"),
    ],
)
def test_bad_links(link, message):
    with pytest.raises(UPIError, match=message):
        parse_upi_link(link)


def test_long_notes_from_other_apps_can_still_be_read():
    assert len(parse_upi_link("upi://pay?pa=shop@upi&tn=" + "x" * 100).note) == 100


def test_zero_amount_means_the_payer_enters_it():
    payment = parse_upi_link("upi://pay?pa=shop@upi&am=0.00&mam=0")
    assert (payment.amount, payment.min_amount) == (None, None)
