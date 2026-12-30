import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import vault_secrets


def test_vault_default_addr_is_8300():
    assert vault_secrets.DEFAULT_VAULT_ADDR == "http://127.0.0.1:8300"


def test_vault_hcl_binds_8300():
    hcl = (ROOT / "vault.hcl").read_text(encoding="utf-8")
    assert "127.0.0.1:8300" in hcl
    assert "127.0.0.1:8200" not in hcl
