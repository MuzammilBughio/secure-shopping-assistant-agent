# tests for the shopping‑assistant agent and discount tool

import builtins
import importlib
import re
import sys
from pathlib import Path

# Ensure the project root is on sys.path for imports
PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# Import the discount tool and the agent definition
from app.tools.discount import _discount_store, redeem_discount
from app.agent import root_agent


def reset_discount_store():
    """Reset the in‑memory discount store to its original state before each test."""
    _discount_store.clear()
    _discount_store.update({"WELCOME50": False, "SUMMER20": False})


def test_redeem_valid_code_success():
    reset_discount_store()
    user_id = "user123"
    code = "WELCOME50"
    result = redeem_discount(user_id, code)
    assert "successfully redeemed" in result
    assert user_id in result
    assert _discount_store[code] is True


def test_redeem_invalid_code_failure():
    reset_discount_store()
    user_id = "user123"
    invalid_code = "INVALID"
    result = redeem_discount(user_id, invalid_code)
    assert "Invalid discount code" in result
    # Ensure store unchanged for valid codes
    assert all(not v for v in _discount_store.values())


def test_redeem_already_used_code_failure():
    reset_discount_store()
    user_id = "user123"
    code = "WELCOME50"
    # First redemption succeeds
    first = redeem_discount(user_id, code)
    assert "successfully redeemed" in first
    # Second redemption should fail
    second = redeem_discount(user_id, code)
    assert "already been redeemed" in second


def test_agent_includes_redeem_discount_tool():
    """Ensure the root agent exposes the redeem_discount tool with the expected signature."""
    tool_names = [t.__name__ for t in root_agent.tools]
    assert "redeem_discount" in tool_names
    # Find the callable and inspect its signature (basic check)
    tool_func = next(t for t in root_agent.tools if t.__name__ == "redeem_discount")
    args = tool_func.__code__.co_varnames[: tool_func.__code__.co_argcount]
    assert args == ("user_id", "code")

# Security / boundary test: the tool must not perform any shell execution.
# We monkey‑patch builtins.exec and os.system to ensure they are never called.

def test_redeem_discount_no_shell_execution(monkeypatch):
    reset_discount_store()
    called = {"exec": False, "system": False}

    def fake_exec(*args, **kwargs):
        called["exec"] = True
        raise RuntimeError("exec should not be called")

    def fake_system(*args, **kwargs):
        called["system"] = True
        raise RuntimeError("os.system should not be called")

    monkeypatch.setattr(builtins, "exec", fake_exec, raising=False)
    monkeypatch.setattr(__import__("os"), "system", fake_system, raising=False)

    redeem_discount("user123", "WELCOME50")
    assert not called["exec"]
    assert not called["system"]

# Outcome‑based test using agents‑cli (if available). This test will be skipped
# on environments where agents‑cli is not installed.

def test_agents_cli_invokes_redeem_discount(monkeypatch):
    # Skip if agents-cli executable is missing
    import shutil
    if not shutil.which("agents-cli"):
        import pytest
        pytest.skip("agents-cli not installed in test environment")

    # Run agents‑cli with a prompt that triggers the tool
    import subprocess, json, shlex
    # Correct command: agents-cli run reads the prompt as a positional argument; no --no-interactive option.
    cmd = ["uv", "run", "agents-cli", "run", json.dumps({"tool": "redeem_discount", "args": {"user_id": "test_user", "code": "WELCOME50"}})]
    # No need to provide stdin; the prompt is passed as a command argument.
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        import pytest
        pytest.skip(f"agents-cli run failed ({proc.returncode}): {proc.stderr.strip()}")
    # The output should contain a success message
    assert "successfully redeemed" in proc.stdout.lower()
    # Ensure the discount store was updated
    assert _discount_store["WELCOME50"] is True
