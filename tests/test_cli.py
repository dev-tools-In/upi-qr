import json

import pytest

from upi_qr.cli import main


@pytest.fixture
def cli(capsys):
    def call(*args):
        code = main(list(args))
        out, err = capsys.readouterr()
        return code, out, err

    return call


def test_create_prints_only_the_link_when_piped(cli):
    assert cli("create", "shop@upi", "--name", "Asha Stores", "--amount", "499") == (
        0,
        "upi://pay?pa=shop@upi&pn=Asha%20Stores&am=499.00&cu=INR\n",
        "",
    )


def test_create_show_draws_the_qr(cli):
    code, out, _ = cli("create", "shop@upi", "--show")
    assert code == 0
    assert "\u2588" in out


@pytest.mark.parametrize(("name", "start"), [("pay.png", b"\x89PNG"), ("pay.svg", b"<?xml")])
def test_create_saves_a_file(cli, tmp_path, name, start):
    path = tmp_path / name
    assert cli("create", "shop@upi", "-o", str(path))[0] == 0
    assert path.read_bytes().startswith(start)


def test_create_reports_unwritable_or_unknown_output(cli, tmp_path):
    for path in (tmp_path / "missing" / "pay.png", tmp_path / "pay.xyz"):
        code, _, err = cli("create", "shop@upi", "-o", str(path))
        assert code == 1
        assert err.startswith("upi-qr: ")


def test_read_as_text_and_json(cli):
    link = "upi://pay?pa=shop@upi&pn=Asha%20Stores&am=499.5&mid=7"
    code, out, _ = cli("read", link)
    assert code == 0
    assert "Asha Stores" in out
    data = json.loads(cli("read", link, "--json")[1])
    assert data["upi_id"] == "shop@upi"
    assert data["amount"] == "499.50"
    assert data["extra"] == {"mid": "7"}


def test_errors_exit_1(cli):
    code, out, err = cli("create", "not-an-id")
    assert (code, out) == (1, "")
    assert "UPI ID" in err
    assert cli("read", "https://example.com")[0] == 1


def test_create_saves_a_text_file(cli, tmp_path):
    path = tmp_path / "pay.txt"
    assert cli("create", "shop@upi", "-o", str(path))[0] == 0
    assert set(path.read_text().split()[0]) <= {"0", "1"}


def test_create_show_also_draws_when_saving(cli, tmp_path):
    path = tmp_path / "pay.svg"
    code, out, _ = cli("create", "shop@upi", "-o", str(path), "--show")
    assert code == 0
    assert "\u2588" in out
    assert path.exists()


def test_read_escapes_control_characters_in_a_signature(cli):
    code, out, _ = cli("read", "upi://pay?pa=shop@upi&sign=%1B[31m")
    assert code == 0
    assert "\x1b" not in out
    assert "signature: '\\x1b[31m'" in out
