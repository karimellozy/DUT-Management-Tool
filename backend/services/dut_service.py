"""
services/dut_service.py — All business logic for DUT port management.

Responsibilities:
  - Parse link-distribution reference strings
  - Validate add/remove port operations
  - Calculate per-link loads
  - Build response DTOs for visualization
"""

import re
from typing import Any, Dict, List, Optional, Tuple

from models import (
    DUTConfig,
    DUTSummaryDTO,
    LinkPortDTO,
    LinkStateDTO,
    PortStateDTO,
    PortsGroupConfig,
    PortsGroupStateDTO,
    StandalonePortDTO,
)

# ─────────────────────────────────────────────
#  Constants
# ─────────────────────────────────────────────

VALID_SPEEDS: List[int] = [100, 200, 400, 800, 1600]

# Maps numeric speed → config field name on PortsGroupConfig
SPEED_TO_FIELD: Dict[int, str] = {
    100: "ports_100G_enabled",
    200: "ports_200G_enabled",
    400: "ports_400G_enabled",
    800: "ports_800G_enabled",
    1600: "ports_1600G_enabled",
}

# Regex patterns for port reference strings
_RE_GROUP = re.compile(r"ports_groups\[(\d+)\]\.ports_number\[(\d+)\]")
_RE_SA = re.compile(r"stand_alone_ports\[(\d+)\]")


# ─────────────────────────────────────────────
#  Reference parsing
# ─────────────────────────────────────────────

def parse_port_ref(ref: str) -> Tuple[str, List[int]]:
    """
    Parse a port reference string from the link-distribution JSON.

    Returns:
        ("group",      [group_array_idx, port_index])
        ("standalone", [sa_array_idx])

    Raises:
        ValueError if the reference format is not recognised.
    """
    m = _RE_GROUP.fullmatch(ref.strip())
    if m:
        return "group", [int(m.group(1)), int(m.group(2))]

    m = _RE_SA.fullmatch(ref.strip())
    if m:
        return "standalone", [int(m.group(1))]

    raise ValueError(
        f"Unrecognised port reference: '{ref}'. "
        "Expected 'ports_groups[i].ports_number[j]' or 'stand_alone_ports[k]'."
    )


# ─────────────────────────────────────────────
#  Speed helpers
# ─────────────────────────────────────────────

def get_enabled_speeds(group_cfg: PortsGroupConfig, port_idx: int) -> List[int]:
    """
    Return the list of speeds that are enabled (bit = 1) for the given
    port slot index within a Ports Group.
    """
    enabled = []
    for speed, field in SPEED_TO_FIELD.items():
        bit_array: List[int] = getattr(group_cfg, field)
        if port_idx < len(bit_array) and bit_array[port_idx] == 1:
            enabled.append(speed)
    return sorted(enabled)


# ─────────────────────────────────────────────
#  Port operations (mutate dut_data in-place)
# ─────────────────────────────────────────────

def add_port(dut_data: Dict[str, Any], group_id: int, port_idx: int, speed: int) -> None:
    """
    Validate and add a port to a Ports Group at runtime.
    Raises ValueError with a descriptive message on any validation failure.
    """
    config: DUTConfig = dut_data["config"]

    # 1. Locate the group
    group_cfg = _find_group(config, group_id)
    if group_cfg is None:
        raise ValueError(f"Ports Group with id={group_id} not found in this DUT.")

    # 2. Port index range
    if not (0 <= port_idx < group_cfg.ports_number):
        raise ValueError(
            f"Port index {port_idx} is out of range for Group {group_id} "
            f"(valid: 0–{group_cfg.ports_number - 1})."
        )

    # 3. Speed is a recognised value
    if speed not in VALID_SPEEDS:
        raise ValueError(
            f"Speed {speed}G is invalid. Valid speeds: "
            + ", ".join(f"{s}G" for s in VALID_SPEEDS)
        )

    # 4. Port slot not already occupied
    runtime: Dict[int, Dict[int, int]] = dut_data["runtime_ports"]
    if group_id in runtime and port_idx in runtime[group_id]:
        occupied_speed = runtime[group_id][port_idx]
        raise ValueError(
            f"Port {port_idx} in Group {group_id} is already active at "
            f"{occupied_speed}G. Remove it before reconfiguring."
        )

    # 5. Speed is enabled at this port slot
    enabled = get_enabled_speeds(group_cfg, port_idx)
    if speed not in enabled:
        enabled_str = ", ".join(f"{s}G" for s in enabled) or "none"
        raise ValueError(
            f"Speed {speed}G is not enabled for port {port_idx} in Group {group_id}. "
            f"Enabled speeds at this slot: {enabled_str}."
        )

    # All checks passed — persist
    runtime.setdefault(group_id, {})[port_idx] = speed


def remove_port(dut_data: Dict[str, Any], group_id: int, port_idx: int) -> None:
    """
    Remove an active port from a Ports Group at runtime.
    Raises ValueError if the group or active port is not found.
    """
    config: DUTConfig = dut_data["config"]

    if _find_group(config, group_id) is None:
        raise ValueError(f"Ports Group with id={group_id} not found in this DUT.")

    runtime: Dict[int, Dict[int, int]] = dut_data["runtime_ports"]
    if group_id not in runtime or port_idx not in runtime[group_id]:
        raise ValueError(
            f"Port {port_idx} in Group {group_id} is not currently active."
        )

    del runtime[group_id][port_idx]
    # Clean up empty group entries
    if not runtime[group_id]:
        del runtime[group_id]


# ─────────────────────────────────────────────
#  Load calculation
# ─────────────────────────────────────────────

def calculate_link_loads(dut_data: Dict[str, Any]) -> Dict[str, LinkStateDTO]:
    """
    Compute the current load (sum of active port speeds in G) for every link.
    Returns a mapping of link_id → LinkStateDTO.
    """
    config: DUTConfig = dut_data["config"]
    link_distribution: Dict[str, List[str]] = dut_data["link_distribution"]
    runtime: Dict[int, Dict[int, int]] = dut_data["runtime_ports"]

    result: Dict[str, LinkStateDTO] = {}

    for link_id, port_refs in link_distribution.items():
        total_load = 0
        port_dtos: List[LinkPortDTO] = []

        for ref in port_refs:
            ref_type, indices = parse_port_ref(ref)

            if ref_type == "standalone":
                sa_cfg = config.stand_alone_ports[indices[0]]
                total_load += sa_cfg.speed
                port_dtos.append(
                    LinkPortDTO(
                        type="standalone",
                        ref=ref,
                        sa_id=sa_cfg.id,
                        speed=sa_cfg.speed,
                        active=True,
                    )
                )

            else:  # "group"
                group_arr_idx, port_idx = indices
                group_cfg = config.ports_groups[group_arr_idx]
                gid = group_cfg.id
                current_speed: Optional[int] = runtime.get(gid, {}).get(port_idx)
                enabled = get_enabled_speeds(group_cfg, port_idx)

                if current_speed is not None:
                    total_load += current_speed

                port_dtos.append(
                    LinkPortDTO(
                        type="group",
                        ref=ref,
                        group_id=gid,
                        port_index=port_idx,
                        speed=current_speed,
                        active=current_speed is not None,
                        enabled_speeds=enabled,
                    )
                )

        result[link_id] = LinkStateDTO(
            link_id=link_id,
            load=total_load,
            ports=port_dtos,
        )

    return result


# ─────────────────────────────────────────────
#  Full DUT summary (for frontend visualization)
# ─────────────────────────────────────────────

def build_dut_summary(dut_data: Dict[str, Any]) -> DUTSummaryDTO:
    """
    Assemble the complete DUT state DTO used by the frontend to render the
    current architecture, port states, and link loads.
    """
    config: DUTConfig = dut_data["config"]
    runtime: Dict[int, Dict[int, int]] = dut_data["runtime_ports"]

    groups_state: List[PortsGroupStateDTO] = []
    for group_cfg in config.ports_groups:
        ports_state: List[PortStateDTO] = []
        for i in range(group_cfg.ports_number):
            speed = runtime.get(group_cfg.id, {}).get(i)
            ports_state.append(
                PortStateDTO(
                    index=i,
                    speed=speed,
                    active=speed is not None,
                    enabled_speeds=get_enabled_speeds(group_cfg, i),
                )
            )
        groups_state.append(
            PortsGroupStateDTO(
                id=group_cfg.id,
                ports_number=group_cfg.ports_number,
                ports=ports_state,
            )
        )

    sa_dtos = [
        StandalonePortDTO(id=sa.id, speed=sa.speed)
        for sa in config.stand_alone_ports
    ]

    links = calculate_link_loads(dut_data)
    total_active = sum(len(v) for v in runtime.values())

    return DUTSummaryDTO(
        id=dut_data["id"],
        groups=groups_state,
        standalone_ports=sa_dtos,
        links=links,
        total_active_group_ports=total_active,
    )


# ─────────────────────────────────────────────
#  Internal helpers
# ─────────────────────────────────────────────

def _find_group(config: DUTConfig, group_id: int) -> Optional[PortsGroupConfig]:
    """Return the PortsGroupConfig matching group_id, or None."""
    return next((g for g in config.ports_groups if g.id == group_id), None)
