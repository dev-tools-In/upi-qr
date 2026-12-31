# upi-qr

[![PyPI](https://img.shields.io/pypi/v/upi-qr.svg)](https://pypi.org/project/upi-qr/)
[![CI](https://github.com/dev-tools-In/upi-qr/actions/workflows/ci.yml/badge.svg)](https://github.com/dev-tools-In/upi-qr/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](https://github.com/dev-tools-In/upi-qr/blob/main/LICENSE)

Create, read and check **UPI payment links** (`upi://pay`) in Python, and turn them into **QR codes** for
invoices, bills and checkout pages. Works offline, fully typed, no Pillow needed.

```sh
pip install upi-qr
```

```python
from upi_qr import UPIPayment, parse_upi_link

payment = UPIPayment("shop@upi", name="Asha Stores", amount="499.50", reference="INV-42")
payment.link  # 'upi://pay?pa=shop@upi&pn=Asha%20Stores&tr=INV-42&am=499.50&cu=INR'
payment.qr().save("invoice.png", scale=8)  # or .svg, .pdf, .eps

scanned = parse_upi_link("upi://pay?pa=shop@upi&pn=Asha+Stores&am=499.5")
scanned.name  # 'Asha Stores'
scanned.amount  # Decimal('499.50')
```

## Why not build the string yourself?

- `urllib.parse.urlencode` writes spaces as `+`. The NPCI specification uses `%20`.
- An unescaped `&` in a shop name can add or change parameters, including the amount.
- Float arithmetic gives amounts such as `0.30000000000000004`. This package uses `Decimal` and raises an
  error for more than two decimals. It never rounds silently.

## Create

Only the UPI ID is required. Leave out `amount` to let the payer enter it, as on a shop counter QR code.

| Field | UPI parameter | Rule |
|---|---|---|
| `upi_id` | `pa` | `name@bank` |
| `name` | `pn` | |
| `amount` | `am` | more than 0, at most 2 decimals |
| `note` | `tn` | at most 80 characters |
| `reference` | `tr` | your order or invoice number |
| `merchant_code` | `mc` | 4 digits |
| `min_amount` | `mam` | not more than `amount` |
| `transaction_id` | `tid` | |
| `url` | `url` | http or https |
| `mode` | `mode` | 2 digits |
| `org_id` | `orgid` | 6 digits |
| `extra` | any other | for example `{"mid": "1234"}`; each name once, ignoring case |

`payment.qr()` returns a [segno](https://segno.readthedocs.io/) QR code, so you can set colours, print it in
a terminal or embed it in HTML with `payment.qr().svg_inline(scale=4)`.

## Read

`parse_upi_link` reads links written by other apps:

- Unknown parameters go into `extra`.
- Empty and `null` values, and an amount of 0, become `None`.
- A repeated parameter is an error, because two apps could read different payees from the same link.
- A signature is available as `signature`. It is **not verified**, and `payment.link` does not include it.

Everything invalid raises `UPIError`, which is a `ValueError`. A link too long for any QR code makes `payment.qr()`
raise segno's `DataOverflowError`, also a `ValueError`. `is_valid_upi_id("shop@upi")` checks syntax only.

## Command line

```sh
upi-qr create shop@upi --name "Asha Stores" --amount 499 -o invoice.png
upi-qr create shop@upi                       # draws the QR code in the terminal
upi-qr read "upi://pay?pa=shop@upi&am=499" --json
```

## What it does not do

It makes no network requests. It cannot tell whether a UPI ID exists or whether a payment was made. Confirm
payments with your bank or payment provider, not with a screenshot from the payer.

Mandate links and Bharat QR (EMV) codes are not supported.

This is an independent project, not affiliated with NPCI. The rules follow the public *UPI Linking
Specifications 1.6* and Google Pay's developer documentation.

## Development

```sh
pip install -e . pytest mypy ruff opencv-python-headless
pytest
ruff check . && ruff format --check . && mypy
```

Without `opencv-python-headless` the tests that scan a QR code are skipped.

To release, set the new version in `pyproject.toml` and `src/upi_qr/__init__.py`, add a section for it to
`CHANGELOG.md` and merge to `main`. Then push a matching `vX.Y.Z` tag. The release workflow runs the tests, publishes to
PyPI and creates the GitHub release.

## License

MIT

## Support

If this package saves you time, you can support its development:

[![GitHub Sponsors](https://img.shields.io/badge/Sponsor-GitHub-ea4aaa?logo=githubsponsors&logoColor=white)](https://github.com/sponsors/vjymisal0)
[![Buy Me a Coffee](https://img.shields.io/badge/Buy%20Me%20a%20Coffee-FFDD00?logo=buymeacoffee&logoColor=black)](https://buymeacoffee.com/vjymisal0)
