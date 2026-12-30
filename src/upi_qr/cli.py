from __future__ import annotations

import argparse
import io
import json
import sys
from collections.abc import Sequence
from dataclasses import fields
from typing import Any

from . import __version__
from ._payment import UPIError, UPIPayment, parse_upi_link


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="upi-qr", description="Create and read UPI payment links.")
    parser.add_argument("--version", action="version", version=__version__)
    commands = parser.add_subparsers(dest="command", required=True)

    create = commands.add_parser("create", help="create a payment link and QR code")
    create.add_argument("upi_id", metavar="UPI_ID", help="who gets paid, for example shop@upi")
    create.add_argument("--name", help="payee name shown to the payer")
    create.add_argument("--amount", help="amount in rupees; leave out to let the payer enter it")
    create.add_argument("--note", help="short description of the payment")
    create.add_argument("--reference", help="your order or invoice number")
    create.add_argument("--merchant-code", help="4-digit merchant category code")
    create.add_argument("-o", "--output", metavar="FILE", help="save the QR code as .png, .svg, .pdf or .eps")
    create.add_argument("--show", action="store_true", help="draw the QR code even when output is piped")

    read = commands.add_parser("read", help="show what a payment link contains")
    read.add_argument("link", metavar="LINK", help="a upi://pay link, in quotes")
    read.add_argument("--json", action="store_true", help="print JSON")
    return parser


def _create(opts: argparse.Namespace) -> None:
    payment = UPIPayment(
        opts.upi_id,
        name=opts.name,
        amount=opts.amount,
        note=opts.note,
        reference=opts.reference,
        merchant_code=opts.merchant_code,
    )
    link = payment.link
    if opts.output:
        # The text formats have no scale.
        options: dict[str, Any] = {} if opts.output.lower().endswith((".txt", ".ans")) else {"scale": 8}
        payment.qr().save(opts.output, **options)
    if opts.show or (not opts.output and sys.stdout.isatty()):
        drawing = io.StringIO()
        payment.qr().terminal(drawing, compact=True)
        print(drawing.getvalue())
    print(link)


def _read(opts: argparse.Namespace) -> None:
    payment = parse_upi_link(opts.link)
    data = {f.name: getattr(payment, f.name) for f in fields(payment)}
    if opts.json:
        print(json.dumps(data, indent=2, ensure_ascii=False, default=str))
        return
    for name, value in data.items():
        if value:
            # A signature can hold anything, including codes that would control the terminal.
            text = repr(value) if name == "signature" and not value.isprintable() else value
            print(f"{name.replace('_', ' ')}: {text}")


def main(argv: Sequence[str] | None = None) -> int:
    opts = _parser().parse_args(argv)
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(encoding="utf-8")  # Older Windows consoles default to a legacy code page.
    try:
        (_create if opts.command == "create" else _read)(opts)
    except (UPIError, OSError, ValueError) as e:
        print(f"upi-qr: {e}", file=sys.stderr)
        return 1
    return 0


def run() -> None:
    sys.exit(main())
