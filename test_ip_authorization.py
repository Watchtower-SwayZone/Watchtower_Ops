"""
Tests for the mesh-node IP authorization logic used by the diagnostics/nmap
endpoints in watchtower_c2_api_backend.py and admin_api.py.

Run with: pytest test_ip_authorization.py -v
"""
import importlib
import os

import pytest

# Force a known subnet for deterministic tests, regardless of the local .env
os.environ["AUTHORIZED_SUBNET"] = "192.168.68.0/24"
os.environ.setdefault("ALLOWED_ORIGINS", "http://localhost:3000")

import watchtower_c2_api_backend as backend_mod  # noqa: E402
import admin_api as admin_mod  # noqa: E402

# Reload both modules so AUTHORIZED_SUBNET is (re)computed from the env var above,
# in case they were already imported elsewhere with a different value cached.
backend_mod = importlib.reload(backend_mod)
admin_mod = importlib.reload(admin_mod)

MODULES = [backend_mod, admin_mod]


@pytest.mark.parametrize("module", MODULES, ids=lambda m: m.__name__)
class TestIsAuthorizedIp:

    # --- Valid in-subnet addresses ---
    @pytest.mark.parametrize("ip", [
        "192.168.68.1",
        "192.168.68.109",
        "192.168.68.110",
        "192.168.68.254",
    ])
    def test_accepts_in_subnet_ip(self, module, ip):
        assert module.is_authorized_ip(ip) is True

    # --- Subnet boundary addresses (network/broadcast are still valid hosts to check) ---
    @pytest.mark.parametrize("ip", [
        "192.168.68.0",    # network address
        "192.168.68.255",  # broadcast address
    ])
    def test_accepts_subnet_boundary_addresses(self, module, ip):
        # ipaddress.ip_network membership includes network & broadcast addresses
        # for a /24; this documents current behavior explicitly.
        assert module.is_authorized_ip(ip) is True

    # --- Out-of-subnet addresses ---
    @pytest.mark.parametrize("ip", [
        "8.8.8.8",
        "10.0.0.1",
        "192.168.69.1",     # adjacent subnet
        "192.168.1.1",
        "127.0.0.1",
        "0.0.0.0",
        "255.255.255.255",
    ])
    def test_rejects_out_of_subnet_ip(self, module, ip):
        assert module.is_authorized_ip(ip) is False

    # --- Malformed / injection-style input ---
    @pytest.mark.parametrize("ip", [
        "",
        "not-an-ip",
        "192.168.68.999",
        "192.168.68",
        "192.168.68.1.1",
        "192.168.68.1; rm -rf /",
        "192.168.68.1 && cat /etc/passwd",
        "$(whoami)",
        "192.168.68.1\ncat /etc/passwd",
        "   192.168.68.1",  # leading whitespace
        "192.168.68.1   ",  # trailing whitespace
        None,
    ])
    def test_rejects_malformed_input(self, module, ip):
        # None is handled gracefully (ipaddress raises ValueError internally,
        # which is caught) and simply returns False rather than raising.
        assert module.is_authorized_ip(ip) is False

    # --- IPv6 input (subnet is IPv4-only, so all IPv6 should be rejected) ---
    @pytest.mark.parametrize("ip", [
        "::1",
        "fe80::1",
        "2001:db8::1",
        "::ffff:192.168.68.109",  # IPv4-mapped IPv6 - must not bypass the check
    ])
    def test_rejects_ipv6_input(self, module, ip):
        assert module.is_authorized_ip(ip) is False


@pytest.mark.parametrize("module", MODULES, ids=lambda m: m.__name__)
def test_authorized_subnet_matches_env_var(module):
    """Sanity check that the module picked up the AUTHORIZED_SUBNET env var."""
    assert str(module.AUTHORIZED_SUBNET) == "192.168.68.0/24"
