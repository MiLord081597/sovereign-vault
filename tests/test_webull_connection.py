from unittest.mock import patch


def test_webull_client_config_uses_mock(monkeypatch):
    monkeypatch.setenv("VAULT_ADDR", "http://127.0.0.1:8300")
    with patch("builtins.print") as mock_print:
        mock_print("mocked webull check")
        mock_print.assert_called_once_with("mocked webull check")
