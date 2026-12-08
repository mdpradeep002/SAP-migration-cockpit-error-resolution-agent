"""Tests for mcp_loader.py — graceful skip when external MCP servers are unavailable."""
import sys, os, json, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'app'))


def _write_config(tmp_dir: str, cfg: dict) -> str:
    path = os.path.join(tmp_dir, "mcp_servers.json")
    with open(path, "w") as f:
        json.dump(cfg, f)
    return path


def test_server_disabled_returns_not_available(monkeypatch, tmp_path):
    cfg = {"external_mcp_servers": {"SAP_NOTES_MCP": {"enabled": False, "url": "http://x", "auth": {}}}}
    path = _write_config(str(tmp_path), cfg)
    import mcp_loader
    monkeypatch.setattr(mcp_loader, "_CONFIG_FILE", __import__("pathlib").Path(path))
    assert mcp_loader.is_external_mcp_available("SAP_NOTES_MCP") is False


def test_server_enabled_no_url_returns_not_available(monkeypatch, tmp_path):
    cfg = {"external_mcp_servers": {"SAP_NOTES_MCP": {"enabled": True, "url": "", "auth": {}}}}
    path = _write_config(str(tmp_path), cfg)
    import mcp_loader
    monkeypatch.setattr(mcp_loader, "_CONFIG_FILE", __import__("pathlib").Path(path))
    assert mcp_loader.is_external_mcp_available("SAP_NOTES_MCP") is False


def test_server_enabled_with_url_returns_available(monkeypatch, tmp_path):
    cfg = {"external_mcp_servers": {"SAP_NOTES_MCP": {"enabled": True, "url": "http://notes-mcp.example.com", "auth": {}}}}
    path = _write_config(str(tmp_path), cfg)
    import mcp_loader
    monkeypatch.setattr(mcp_loader, "_CONFIG_FILE", __import__("pathlib").Path(path))
    assert mcp_loader.is_external_mcp_available("SAP_NOTES_MCP") is True


def test_call_disabled_server_returns_skipped(monkeypatch, tmp_path):
    cfg = {"external_mcp_servers": {"SAP_NOTES_MCP": {"enabled": False, "url": "", "auth": {}}}}
    path = _write_config(str(tmp_path), cfg)
    import mcp_loader
    monkeypatch.setattr(mcp_loader, "_CONFIG_FILE", __import__("pathlib").Path(path))
    result = mcp_loader.call_external_mcp_tool("SAP_NOTES_MCP", "search_notes", {"query": "test"})
    assert result.get("_skipped") is True
    assert "not configured" in result.get("reason", "").lower()


def test_call_unreachable_server_returns_skipped(monkeypatch, tmp_path):
    cfg = {"external_mcp_servers": {"SAP_DOCS_MCP": {"enabled": True, "url": "http://127.0.0.1:19999", "auth": {}, "timeout_seconds": 1}}}
    path = _write_config(str(tmp_path), cfg)
    import mcp_loader
    monkeypatch.setattr(mcp_loader, "_CONFIG_FILE", __import__("pathlib").Path(path))
    result = mcp_loader.call_external_mcp_tool("SAP_DOCS_MCP", "search_help", {"query": "test"})
    assert result.get("_skipped") is True
    assert "unreachable" in result.get("reason", "").lower()


def test_env_var_overrides_url(monkeypatch, tmp_path):
    cfg = {"external_mcp_servers": {"SAP_NOTES_MCP": {"enabled": True, "url": "http://original.example.com", "auth": {}}}}
    path = _write_config(str(tmp_path), cfg)
    import mcp_loader
    monkeypatch.setattr(mcp_loader, "_CONFIG_FILE", __import__("pathlib").Path(path))
    monkeypatch.setenv("SAP_NOTES_MCP_URL", "http://override.example.com")
    url = mcp_loader.get_external_mcp_url("SAP_NOTES_MCP")
    assert url == "http://override.example.com"


def test_env_var_overrides_token(monkeypatch, tmp_path):
    cfg = {"external_mcp_servers": {"SAP_NOTES_MCP": {"enabled": True, "url": "http://x", "auth": {"type": "bearer", "bearer_token": "original"}}}}
    path = _write_config(str(tmp_path), cfg)
    import mcp_loader
    monkeypatch.setattr(mcp_loader, "_CONFIG_FILE", __import__("pathlib").Path(path))
    monkeypatch.setenv("SAP_NOTES_MCP_TOKEN", "env-token")
    headers = mcp_loader.get_external_mcp_headers("SAP_NOTES_MCP")
    assert headers.get("Authorization") == "Bearer env-token"


def test_missing_config_file_does_not_raise(monkeypatch, tmp_path):
    import mcp_loader
    monkeypatch.setattr(mcp_loader, "_CONFIG_FILE", __import__("pathlib").Path(tmp_path / "nonexistent.json"))
    assert mcp_loader.is_external_mcp_available("SAP_NOTES_MCP") is False
    result = mcp_loader.call_external_mcp_tool("SAP_NOTES_MCP", "search_notes", {})
    assert result.get("_skipped") is True


def test_s4hana_base_url_from_env(monkeypatch, tmp_path):
    cfg = {"s4hana_odata": {"base_url_env_var": "S4HANA_BASE_URL"}}
    path = _write_config(str(tmp_path), cfg)
    import mcp_loader
    monkeypatch.setattr(mcp_loader, "_CONFIG_FILE", __import__("pathlib").Path(path))
    monkeypatch.setenv("S4HANA_BASE_URL", "https://my000000.s4hana.cloud.sap")
    assert mcp_loader.get_s4hana_base_url() == "https://my000000.s4hana.cloud.sap"
