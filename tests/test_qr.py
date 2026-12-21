import pytest

from upi_qr import UPIPayment

cv2 = pytest.importorskip("cv2", reason="opencv-python-headless is needed to scan the QR codes")

PAYMENTS = [
    UPIPayment("shop@upi"),
    UPIPayment("shop@upi", name="Asha & Sons", amount="499.50", note="Order 12", reference="INV-2026-0042"),
    UPIPayment("shop@upi", name="आशा स्टोर्स", note="x" * 80, url="https://shop.example/bill/42"),
]


@pytest.mark.parametrize("payment", PAYMENTS)
def test_saved_qr_scans_back_to_the_link(payment, tmp_path):
    path = tmp_path / "pay.png"
    payment.qr().save(str(path), scale=8)
    text, *_ = cv2.QRCodeDetector().detectAndDecode(cv2.imread(str(path)))
    assert text == payment.link
