"""
models.py — Pydantic schemas for DUT configuration, link distribution, and API requests/responses.
"""

from typing import Dict, List, Optional, Any
from pydantic import BaseModel, field_validator


# ─────────────────────────────────────────────
#  Configuration schemas (from JSON files)
# ─────────────────────────────────────────────

class PortsGroupConfig(BaseModel):
    """Static compile-time configuration for one Ports Group."""
    id: int
    ports_number: int
    ports_1600G_enabled: List[int]
    ports_800G_enabled: List[int]
    ports_400G_enabled: List[int]
    ports_200G_enabled: List[int]
    ports_100G_enabled: List[int]

    @field_validator(
        "ports_1600G_enabled",
        "ports_800G_enabled",
        "ports_400G_enabled",
        "ports_200G_enabled",
        "ports_100G_enabled",
    )
    @classmethod
    def validate_bit_array(cls, v: List[int]) -> List[int]:
        for bit in v:
            if bit not in (0, 1):
                raise ValueError("Bit-array values must be 0 or 1")
        return v


class StandalonePortConfig(BaseModel):
    """Static compile-time configuration for one Stand-Alone Port."""
    id: int
    speed: int  # in G e.g. 100, 200, 400, 800, 1600

    @field_validator("speed")
    @classmethod
    def validate_speed(cls, v: int) -> int:
        if v not in (100, 200, 400, 800, 1600):
            raise ValueError(f"Invalid speed {v}G. Must be one of 100, 200, 400, 800, 1600")
        return v


class DUTConfig(BaseModel):
    """Full DUT configuration as described in DUT Configuration JSON."""
    ports_groups: List[PortsGroupConfig] = []
    stand_alone_ports: List[StandalonePortConfig] = []


# ─────────────────────────────────────────────
#  API Request schemas
# ─────────────────────────────────────────────

class DUTCreateRequest(BaseModel):
    """
    Payload to create a new DUT.
    Combines the DUT Configuration JSON and the Link Distribution JSON.
    """
    dut_config: DUTConfig
    # keys are link IDs (strings like "1", "2", ...)
    # values are lists of port reference strings:
    #   "ports_groups[<array_idx>].ports_number[<port_idx>]"
    #   "stand_alone_ports[<array_idx>]"
    link_distribution: Dict[str, List[str]]


class AddPortRequest(BaseModel):
    """Request to dynamically add a port to a Ports Group at runtime."""
    group_id: int
    port_index: int  # 0-based position within the group
    speed: int       # in G


class RemovePortRequest(BaseModel):
    """Request to dynamically remove an active port from a Ports Group."""
    group_id: int
    port_index: int


# ─────────────────────────────────────────────
#  API Response schemas
# ─────────────────────────────────────────────

class PortStateDTO(BaseModel):
    """State of a single port slot inside a Ports Group."""
    index: int
    speed: Optional[int]          # None = not yet added at runtime
    active: bool
    enabled_speeds: List[int]     # speeds that are compiled-in for this slot


class PortsGroupStateDTO(BaseModel):
    id: int
    ports_number: int
    ports: List[PortStateDTO]


class StandalonePortDTO(BaseModel):
    id: int
    speed: int


class LinkPortDTO(BaseModel):
    """One port entry inside a link."""
    type: str            # "group" | "standalone"
    ref: str             # raw reference string
    group_id: Optional[int] = None
    port_index: Optional[int] = None
    sa_id: Optional[int] = None
    speed: Optional[int] = None   # None for inactive group ports
    active: bool
    enabled_speeds: List[int] = []


class LinkStateDTO(BaseModel):
    link_id: str
    load: int            # sum of active port speeds in G
    ports: List[LinkPortDTO]


class DUTSummaryDTO(BaseModel):
    id: str
    groups: List[PortsGroupStateDTO]
    standalone_ports: List[StandalonePortDTO]
    links: Dict[str, LinkStateDTO]
    total_active_group_ports: int


class ErrorResponse(BaseModel):
    detail: str
