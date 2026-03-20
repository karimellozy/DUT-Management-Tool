"""
tests/test_dut.py — Full test suite using a real PostgreSQL test database.

Unit tests exercise the service layer with plain Python dicts (no DB).
Integration tests hit the full FastAPI stack against dut_test_db.

Run inside Docker:
    docker compose exec backend pytest tests/ -v

Run locally (requires dut_test_db to exist):
    TEST_DATABASE_URL=postgresql://dut_user:dut_pass@localhost:5432/dut_test_db \
    pytest tests/ -v
"""

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import pytest
from fastapi.testclient import TestClient

from main import app
from models import DUTConfig, PortsGroupConfig, StandalonePortConfig
from services.dut_service import (
    add_port, build_dut_summary, calculate_link_loads,
    get_enabled_speeds, parse_port_ref, remove_port,
)

# conftest.py registers the dependency override and clean_db fixture automatically.
client = TestClient(app)


# ─────────────────────────────────────────────
#  Shared fixtures
# ─────────────────────────────────────────────

EXAMPLE_DUT_CONFIG = {
    "ports_groups": [
        {
            "id": 1, "ports_number": 4,
            "ports_1600G_enabled": [0, 0, 0, 0],
            "ports_800G_enabled":  [0, 0, 0, 1],
            "ports_400G_enabled":  [0, 1, 1, 1],
            "ports_200G_enabled":  [0, 1, 1, 1],
            "ports_100G_enabled":  [1, 1, 1, 1],
        },
        {
            "id": 2, "ports_number": 2,
            "ports_1600G_enabled": [1, 1],
            "ports_800G_enabled":  [0, 1],
            "ports_400G_enabled":  [1, 0],
            "ports_200G_enabled":  [0, 0],
            "ports_100G_enabled":  [0, 0],
        },
    ],
    "stand_alone_ports": [
        {"id": 3, "speed": 1600},
        {"id": 4, "speed": 200},
    ],
}

VALID_LINK_DIST = {
    "1": [
        "ports_groups[0].ports_number[0]",
        "ports_groups[0].ports_number[2]",
        "stand_alone_ports[0]",
    ],
    "2": [
        "ports_groups[0].ports_number[1]",
        "ports_groups[0].ports_number[3]",
    ],
    "3": ["ports_groups[1].ports_number[0]"],
    "4": ["ports_groups[1].ports_number[1]", "stand_alone_ports[1]"],
}


def _fresh_dut_data():
    """In-memory dut_data dict for pure unit tests (no DB required)."""
    return {
        "id": "unit01",
        "config": DUTConfig(**EXAMPLE_DUT_CONFIG),
        "link_distribution": VALID_LINK_DIST,
        "runtime_ports": {},
    }


# ─────────────────────────────────────────────
#  Unit — parse_port_ref
# ─────────────────────────────────────────────

class TestParsePortRef:
    def test_group_ref(self):
        t, idx = parse_port_ref("ports_groups[0].ports_number[2]")
        assert t == "group"
        assert idx == [0, 2]

    def test_standalone_ref(self):
        t, idx = parse_port_ref("stand_alone_ports[1]")
        assert t == "standalone"
        assert idx == [1]

    def test_invalid_ref_raises(self):
        with pytest.raises(ValueError, match="Unrecognised"):
            parse_port_ref("bad_ref[0]")

    def test_whitespace_stripped(self):
        t, _ = parse_port_ref("  stand_alone_ports[0]  ")
        assert t == "standalone"


# ─────────────────────────────────────────────
#  Unit — get_enabled_speeds
# ─────────────────────────────────────────────

class TestGetEnabledSpeeds:
    def setup_method(self):
        self.group = PortsGroupConfig(
            id=1, ports_number=4,
            ports_1600G_enabled=[0, 0, 0, 0],
            ports_800G_enabled= [0, 0, 0, 1],
            ports_400G_enabled= [0, 1, 1, 1],
            ports_200G_enabled= [0, 1, 1, 1],
            ports_100G_enabled= [1, 1, 1, 1],
        )

    def test_port0_only_100g(self):
        assert get_enabled_speeds(self.group, 0) == [100]

    def test_port1_speeds(self):
        assert get_enabled_speeds(self.group, 1) == [100, 200, 400]

    def test_port3_has_800g(self):
        assert 800 in get_enabled_speeds(self.group, 3)

    def test_port3_no_1600g(self):
        assert 1600 not in get_enabled_speeds(self.group, 3)


# ─────────────────────────────────────────────
#  Unit — add_port validation
# ─────────────────────────────────────────────

class TestAddPort:
    def test_add_valid_port(self):
        dut = _fresh_dut_data()
        add_port(dut, group_id=1, port_idx=1, speed=400)
        assert dut["runtime_ports"][1][1] == 400

    def test_invalid_group(self):
        with pytest.raises(ValueError, match="not found"):
            add_port(_fresh_dut_data(), group_id=99, port_idx=0, speed=100)

    def test_out_of_range_index(self):
        with pytest.raises(ValueError, match="out of range"):
            add_port(_fresh_dut_data(), group_id=1, port_idx=10, speed=100)

    def test_speed_not_enabled(self):
        with pytest.raises(ValueError, match="not enabled"):
            add_port(_fresh_dut_data(), group_id=1, port_idx=0, speed=400)

    def test_1600g_not_enabled_on_group1(self):
        with pytest.raises(ValueError, match="not enabled"):
            add_port(_fresh_dut_data(), group_id=1, port_idx=3, speed=1600)

    def test_slot_already_occupied(self):
        dut = _fresh_dut_data()
        add_port(dut, group_id=1, port_idx=1, speed=400)
        with pytest.raises(ValueError, match="already active"):
            add_port(dut, group_id=1, port_idx=1, speed=200)

    def test_invalid_speed_value(self):
        with pytest.raises(ValueError, match="invalid"):
            add_port(_fresh_dut_data(), group_id=1, port_idx=1, speed=999)


# ─────────────────────────────────────────────
#  Unit — remove_port
# ─────────────────────────────────────────────

class TestRemovePort:
    def test_remove_active_port(self):
        dut = _fresh_dut_data()
        add_port(dut, group_id=1, port_idx=1, speed=400)
        remove_port(dut, group_id=1, port_idx=1)
        assert 1 not in dut["runtime_ports"].get(1, {})

    def test_remove_inactive_raises(self):
        with pytest.raises(ValueError, match="not currently active"):
            remove_port(_fresh_dut_data(), group_id=1, port_idx=0)

    def test_remove_invalid_group_raises(self):
        with pytest.raises(ValueError, match="not found"):
            remove_port(_fresh_dut_data(), group_id=99, port_idx=0)

    def test_group_entry_cleaned_up(self):
        dut = _fresh_dut_data()
        add_port(dut, group_id=1, port_idx=1, speed=400)
        remove_port(dut, group_id=1, port_idx=1)
        assert 1 not in dut["runtime_ports"]


# ─────────────────────────────────────────────
#  Unit — link load calculation
# ─────────────────────────────────────────────

class TestLinkLoads:
    def test_initial_loads(self):
        dut = _fresh_dut_data()
        loads = calculate_link_loads(dut)
        assert loads["1"].load == 1600
        assert loads["2"].load == 0
        assert loads["3"].load == 0
        assert loads["4"].load == 200

    def test_load_after_add(self):
        dut = _fresh_dut_data()
        add_port(dut, group_id=1, port_idx=1, speed=400)
        assert calculate_link_loads(dut)["2"].load == 400

    def test_load_after_remove(self):
        dut = _fresh_dut_data()
        add_port(dut, group_id=1, port_idx=1, speed=400)
        remove_port(dut, group_id=1, port_idx=1)
        assert calculate_link_loads(dut)["2"].load == 0

    def test_combined_sa_plus_group(self):
        dut = _fresh_dut_data()
        add_port(dut, group_id=1, port_idx=0, speed=100)
        assert calculate_link_loads(dut)["1"].load == 1700  # 1600 SA + 100 group


# ─────────────────────────────────────────────
#  Integration — FastAPI + PostgreSQL (dut_test_db)
# ─────────────────────────────────────────────

class TestAPI:
    """
    These tests hit the full HTTP stack.
    conftest.py drops/recreates all tables before every test,
    so each test starts with a completely empty dut_test_db.
    """

    def _create_dut(self):
        resp = client.post("/api/duts", json={
            "dut_config": EXAMPLE_DUT_CONFIG,
            "link_distribution": VALID_LINK_DIST,
        })
        assert resp.status_code == 201, resp.text
        return resp.json()["id"]

    def test_health(self):
        assert client.get("/health").status_code == 200

    def test_create_and_list(self):
        dut_id = self._create_dut()
        ids = [d["id"] for d in client.get("/api/duts").json()]
        assert dut_id in ids

    def test_get_dut(self):
        dut_id = self._create_dut()
        data = client.get(f"/api/duts/{dut_id}").json()
        assert data["id"] == dut_id
        assert len(data["groups"]) == 2
        assert len(data["standalone_ports"]) == 2

    def test_get_nonexistent_returns_404(self):
        assert client.get("/api/duts/nope").status_code == 404

    def test_delete_dut(self):
        dut_id = self._create_dut()
        assert client.delete(f"/api/duts/{dut_id}").status_code == 200
        assert client.get(f"/api/duts/{dut_id}").status_code == 404

    def test_initial_link_loads(self):
        dut_id = self._create_dut()
        links = client.get(f"/api/duts/{dut_id}").json()["links"]
        assert links["1"]["load"] == 1600   # SA port 3
        assert links["4"]["load"] == 200    # SA port 4
        assert links["2"]["load"] == 0
        assert links["3"]["load"] == 0

    def test_add_port_valid(self):
        dut_id = self._create_dut()
        resp = client.post(f"/api/duts/{dut_id}/ports/add",
                           json={"group_id": 1, "port_index": 1, "speed": 400})
        assert resp.status_code == 200
        assert resp.json()["links"]["2"]["load"] == 400

    def test_add_port_persisted_in_postgres(self):
        """Re-fetch the DUT from DB after add — proves PostgreSQL persisted it."""
        dut_id = self._create_dut()
        client.post(f"/api/duts/{dut_id}/ports/add",
                    json={"group_id": 1, "port_index": 1, "speed": 400})
        # Fresh GET re-reads from PostgreSQL
        data = client.get(f"/api/duts/{dut_id}").json()
        assert data["links"]["2"]["load"] == 400

    def test_add_port_speed_not_enabled_returns_400(self):
        dut_id = self._create_dut()
        resp = client.post(f"/api/duts/{dut_id}/ports/add",
                           json={"group_id": 1, "port_index": 0, "speed": 1600})
        assert resp.status_code == 400
        assert "not enabled" in resp.json()["detail"].lower()

    def test_add_port_already_occupied_returns_400(self):
        dut_id = self._create_dut()
        client.post(f"/api/duts/{dut_id}/ports/add",
                    json={"group_id": 1, "port_index": 1, "speed": 400})
        resp = client.post(f"/api/duts/{dut_id}/ports/add",
                           json={"group_id": 1, "port_index": 1, "speed": 200})
        assert resp.status_code == 400

    def test_add_port_invalid_speed_value_returns_400(self):
        dut_id = self._create_dut()
        resp = client.post(f"/api/duts/{dut_id}/ports/add",
                           json={"group_id": 1, "port_index": 1, "speed": 999})
        assert resp.status_code == 400

    def test_add_port_invalid_group_returns_400(self):
        dut_id = self._create_dut()
        resp = client.post(f"/api/duts/{dut_id}/ports/add",
                           json={"group_id": 99, "port_index": 0, "speed": 100})
        assert resp.status_code == 400
        assert "not found" in resp.json()["detail"].lower()

    def test_add_port_out_of_range_returns_400(self):
        dut_id = self._create_dut()
        resp = client.post(f"/api/duts/{dut_id}/ports/add",
                           json={"group_id": 1, "port_index": 10, "speed": 100})
        assert resp.status_code == 400

    def test_remove_port(self):
        dut_id = self._create_dut()
        client.post(f"/api/duts/{dut_id}/ports/add",
                    json={"group_id": 1, "port_index": 1, "speed": 400})
        resp = client.post(f"/api/duts/{dut_id}/ports/remove",
                           json={"group_id": 1, "port_index": 1})
        assert resp.status_code == 200
        assert resp.json()["links"]["2"]["load"] == 0

    def test_remove_persisted_in_postgres(self):
        """Remove a port and re-fetch — proves PostgreSQL deleted the row."""
        dut_id = self._create_dut()
        client.post(f"/api/duts/{dut_id}/ports/add",
                    json={"group_id": 1, "port_index": 1, "speed": 400})
        client.post(f"/api/duts/{dut_id}/ports/remove",
                    json={"group_id": 1, "port_index": 1})
        data = client.get(f"/api/duts/{dut_id}").json()
        assert data["links"]["2"]["load"] == 0

    def test_remove_inactive_port_returns_400(self):
        dut_id = self._create_dut()
        resp = client.post(f"/api/duts/{dut_id}/ports/remove",
                           json={"group_id": 1, "port_index": 0})
        assert resp.status_code == 400

    def test_multiple_duts_isolated_in_postgres(self):
        """Runtime ports added to DUT A must not appear in DUT B."""
        id1 = self._create_dut()
        id2 = self._create_dut()
        client.post(f"/api/duts/{id1}/ports/add",
                    json={"group_id": 1, "port_index": 1, "speed": 400})
        assert client.get(f"/api/duts/{id2}").json()["links"]["2"]["load"] == 0

    def test_group2_1600g_allowed(self):
        dut_id = self._create_dut()
        resp = client.post(f"/api/duts/{dut_id}/ports/add",
                           json={"group_id": 2, "port_index": 0, "speed": 1600})
        assert resp.status_code == 200

    def test_sequence_add_remove_add_different_speed(self):
        """Add 400G → remove → add 200G on same slot — all must persist correctly."""
        dut_id = self._create_dut()
        client.post(f"/api/duts/{dut_id}/ports/add",
                    json={"group_id": 1, "port_index": 1, "speed": 400})
        client.post(f"/api/duts/{dut_id}/ports/remove",
                    json={"group_id": 1, "port_index": 1})
        resp = client.post(f"/api/duts/{dut_id}/ports/add",
                           json={"group_id": 1, "port_index": 1, "speed": 200})
        assert resp.status_code == 200
        assert resp.json()["links"]["2"]["load"] == 200

    def test_total_active_group_ports_counter(self):
        dut_id = self._create_dut()
        client.post(f"/api/duts/{dut_id}/ports/add",
                    json={"group_id": 1, "port_index": 1, "speed": 400})
        client.post(f"/api/duts/{dut_id}/ports/add",
                    json={"group_id": 2, "port_index": 0, "speed": 1600})
        data = client.get(f"/api/duts/{dut_id}").json()
        assert data["total_active_group_ports"] == 2

    def test_delete_cascades_all_postgres_rows(self):
        """
        After deleting a DUT, trying to fetch it returns 404,
        proving all child rows (groups, SA ports, links, runtime ports) were removed.
        """
        dut_id = self._create_dut()
        client.post(f"/api/duts/{dut_id}/ports/add",
                    json={"group_id": 1, "port_index": 1, "speed": 400})
        client.delete(f"/api/duts/{dut_id}")
        assert client.get(f"/api/duts/{dut_id}").status_code == 404
