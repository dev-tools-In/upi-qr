# Changelog

## 0.2.0 - 2026-12-30

- Stricter: `extra` with two names that differ only in case, such as `mid` and `MID`, is now an error. Before, it made a link that `parse_upi_link` refuses to read.
- Names and other text can now contain the two invisible joiners (U+200C and U+200D) that Hindi, Marathi, Kannada, Malayalam and other scripts use inside words. Before, they were rejected as control characters.
- `upi-qr create -o pay.txt` saves the QR code as text. Before, it stopped with a Python traceback.
- `upi-qr create --show` also draws the QR code when `-o` saves it to a file. Before, `--show` was ignored.
- `upi-qr read` escapes control characters in a signature, so a link cannot send codes to your terminal.
- An `extra` that is not a mapping, and an integer amount of more than 4300 digits, now raise `UPIError`. Before, they raised other errors.

## 0.1.0

- First release: create, read and check UPI payment links, render QR codes, and use the `upi-qr` command.
