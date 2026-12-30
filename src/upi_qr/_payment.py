from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from typing import Any
from urllib.parse import quote, unquote

import segno

_UPI_ID = re.compile(r"[A-Za-z0-9._-]{1,256}@[A-Za-z][A-Za-z0-9.-]{1,63}")
_EXTRA_KEY = re.compile(r"[A-Za-z][A-Za-z0-9_-]*")
_PREFIX = "upi://pay"
_PAISA = Decimal("0.01")
_JOINERS = str.maketrans("", "", "\u200c\u200d")  # Invisible, but Indian scripts need them inside words.
_MAX_NOTE = 80  # Google Pay's documented limit.

# UPI parameter -> UPIPayment field, in the order used by the NPCI specification.
_FIELDS = {
    "pa": "upi_id",
    "pn": "name",
    "mc": "merchant_code",
    "tid": "transaction_id",
    "tr": "reference",
    "tn": "note",
    "am": "amount",
    "mam": "min_amount",
    "cu": "currency",
    "url": "url",
    "mode": "mode",
    "orgid": "org_id",
}
_FORMATS = {
    "merchant_code": (re.compile(r"[0-9]{4}"), "4 digits"),
    "mode": (re.compile(r"[0-9]{2}"), "2 digits"),
    "org_id": (re.compile(r"[0-9]{6}"), "6 digits"),
    "url": (re.compile(r"https?://\S+", re.IGNORECASE), "an http or https URL"),
}


class UPIError(ValueError):
    """A UPI ID, payment field or payment link is not valid."""


def is_valid_upi_id(value: object) -> bool:
    """Check the syntax of a UPI ID such as ``name@bank``. This cannot tell whether the ID exists."""
    return isinstance(value, str) and _UPI_ID.fullmatch(value) is not None


def _amount(name: str, value: Any) -> Decimal:
    try:
        if isinstance(value, bool) or not isinstance(value, int | float | str | Decimal):
            raise InvalidOperation
        amount = Decimal(str(value))
        if not amount.is_finite():
            raise InvalidOperation
        rounded = amount.quantize(_PAISA)
    except InvalidOperation:
        raise UPIError(f"{name} must be a number, got {value!r}") from None
    except ValueError:  # Python refuses to print integers of more than 4300 digits.
        raise UPIError(f"{name} has too many digits") from None
    if amount <= 0:
        raise UPIError(f"{name} must be more than 0, got {value!r}")
    if amount != rounded:
        raise UPIError(f"{name} can have at most 2 decimals, got {value!r}")
    return rounded


@dataclass(frozen=True)
class UPIPayment:
    """A UPI payment request. Leave ``amount`` out to let the payer enter it."""

    upi_id: str
    name: str | None = None
    amount: Decimal | int | float | str | None = None
    note: str | None = None
    reference: str | None = None
    merchant_code: str | None = None
    transaction_id: str | None = None
    min_amount: Decimal | int | float | str | None = None
    url: str | None = None
    mode: str | None = None
    org_id: str | None = None
    extra: Mapping[str, str] = field(default_factory=dict, hash=False)
    signature: str | None = field(default=None, init=False, compare=False)
    """The signature found by ``parse_upi_link``. It is not verified, and new links do not include it."""

    def __post_init__(self) -> None:
        if not is_valid_upi_id(self.upi_id):
            raise UPIError(f"not a valid UPI ID: {self.upi_id!r}")
        for name in ("amount", "min_amount"):
            if getattr(self, name) is not None:
                object.__setattr__(self, name, _amount(name, getattr(self, name)))
        if self.amount is not None and self.min_amount is not None and self.min_amount > self.amount:  # type: ignore[operator]
            raise UPIError("min_amount cannot be more than amount")
        for name in ("name", "note", "reference", "merchant_code", "transaction_id", "url", "mode", "org_id"):
            value = getattr(self, name)
            if value is None:
                continue
            _check_text(name, value)
            if name in _FORMATS and not _FORMATS[name][0].fullmatch(value):
                raise UPIError(f"{name} must be {_FORMATS[name][1]}, got {value!r}")
        if not isinstance(self.extra, Mapping):
            raise UPIError(f"extra must be a mapping of parameter names to text, got {self.extra!r}")
        seen: set[str] = set()
        for key, value in self.extra.items():
            if not isinstance(key, str) or not _EXTRA_KEY.fullmatch(key):
                raise UPIError(f"extra has a malformed parameter name: {key!r}")
            if key.lower() in _FIELDS or key.lower() == "sign":
                raise UPIError(f"extra cannot set {key!r}")
            if key.lower() in seen:
                raise UPIError(f"extra has {key!r} more than once")
            seen.add(key.lower())
            _check_text(f"extra[{key!r}]", value)
        object.__setattr__(self, "extra", dict(self.extra))

    @property
    def link(self) -> str:
        """The ``upi://pay`` link for this payment."""
        if self.note is not None and len(self.note) > _MAX_NOTE:
            raise UPIError(f"note can have at most {_MAX_NOTE} characters, got {len(self.note)}")
        values = {key: getattr(self, name) for key, name in _FIELDS.items() if key != "cu"}
        params = {key: "INR" if key == "cu" else values[key] for key in _FIELDS} | dict(self.extra)
        # "@" stays readable, as in the specification. Everything else is escaped, spaces as %20.
        query = "&".join(f"{k}={quote(str(v), safe='@')}" for k, v in params.items() if v is not None)
        return f"{_PREFIX}?{query}"

    def qr(self, error: str = "m") -> segno.QRCode:
        """The link as a ``segno`` QR code. ``error`` is the error correction level: l, m, q or h."""
        return segno.make_qr(self.link, error=error)


def _check_text(name: str, value: object) -> None:
    text = value.translate(_JOINERS) if isinstance(value, str) else ""
    if not text or not text.isprintable():
        raise UPIError(f"{name} must be non-empty text without control characters, got {value!r}")


def parse_upi_link(link: str) -> UPIPayment:
    """Read a ``upi://pay`` link, for example the text of a scanned QR code."""
    if not isinstance(link, str) or link.partition("?")[0].rstrip("/").lower() != _PREFIX:
        raise UPIError(f"not a upi://pay link: {link!r}")
    params: dict[str, str] = {}
    names: dict[str, str] = {}
    for part in link.partition("?")[2].split("&"):
        if not part:
            continue
        name, _, raw = part.partition("=")
        key = name.lower()
        if key in params:
            raise UPIError(f"the link has {name!r} more than once")
        # "+" is part of a Base64 signature. Elsewhere it is a space written by form-style encoders.
        try:
            params[key] = unquote(raw if key == "sign" else raw.replace("+", " "), errors="strict")
        except UnicodeDecodeError:
            raise UPIError(f"{name!r} is not valid UTF-8") from None
        names[key] = name
    # NPCI allows an absent parameter to be sent as empty or null.
    params = {key: value for key, value in params.items() if value and value.lower() != "null"}

    if params.pop("cu", "INR").upper() != "INR":
        raise UPIError("only INR payments are supported")
    signature = params.pop("sign", None)
    fields: dict[str, Any] = {name: params.pop(key) for key, name in _FIELDS.items() if key in params}
    for name in ("amount", "min_amount"):
        if re.fullmatch(r"0+(\.0*)?", fields.get(name, "")):
            del fields[name]  # Static QR codes use 0 when the payer enters the amount.
    payment = UPIPayment(
        fields.pop("upi_id", ""), **fields, extra={names[key]: value for key, value in params.items()}
    )
    object.__setattr__(payment, "signature", signature)
    return payment
