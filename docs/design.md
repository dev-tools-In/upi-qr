# upi-qr design

## Why

As of December 2026, PyPI has one UPI QR generator (`omkarbhosale-upi-qr`) and one tool that points a link
at a specific app (`upi-intent`). The generator needs an amount every time, has no order reference, returns
only PNG images, and depends on pydantic and Pillow. Neither package reads a link into checked fields.
Other Python developers build `upi://pay` strings by hand, usually with `urllib.parse.urlencode`, which writes spaces as `+`. The NPCI
specification uses `%20`. Other common mistakes are float amounts and unescaped `&` in names.

## Scope

- Build a UPI payment link from checked values, and render it as a QR code.
- Read a link back into the same type, keeping parameters it does not know.
- Check the syntax of a UPI ID.
- A command for all three.

Not in scope: checking that a UPI ID exists, confirming payments, creating or verifying signatures,
mandate links, and Bharat QR (EMV) payloads.

## Rules and their sources

| Rule | Source |
|---|---|
| Parameter names, `%20` for spaces, raw `@`, `INR` only, 2-digit `mode`, 6-digit `orgid`, http(s) `url` | NPCI UPI Linking Specifications 1.6 |
| `null` and empty values mean the parameter is absent | NPCI, section 1.2 |
| `sign` covers the exact original text of the link | NPCI, section 1.3 |
| At most two decimals in amounts, notes up to 80 characters | Google Pay for India documentation |

## Decisions

- Amounts are `Decimal`. More than two decimals is an error, never rounded.
- A repeated parameter is an error: two apps could otherwise read different payees from one link.
- A signature is exposed after reading, but new links never include it, because re-encoding the link
  would make it invalid.
- QR codes come from `segno`, which is pure Python and has no dependencies on supported versions.
