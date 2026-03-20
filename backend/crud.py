"""
crud.py — All database read/write operations for DUTs.

This module is the single point of contact between the application logic
and the PostgreSQL database.  The service layer calls these functions;
no other file should import SQLAlchemy sessions directly.
"""

import uuid
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from db_models import DUT, LinkPort, PortsGroup, RuntimePort, StandalonePort
from models import DUTConfig


# ─────────────────────────────────────────────
#  DUT CRUD
# ─────────────────────────────────────────────

def create_dut(db: Session, config: DUTConfig, link_distribution: Dict[str, List[str]]) -> str:
    """
    Persist a new DUT (config + link distribution) to the database.
    Returns the generated DUT ID.
    """
    dut_id = uuid.uuid4().hex[:8]

    # 1. DUT root record
    dut = DUT(id=dut_id)
    db.add(dut)
    db.flush()   # get the PK before inserting children

    # 2. Ports Groups
    for group in config.ports_groups:
        db.add(PortsGroup(
            dut_id=dut_id,
            group_id=group.id,
            ports_number=group.ports_number,
            ports_1600G_enabled=group.ports_1600G_enabled,
            ports_800G_enabled=group.ports_800G_enabled,
            ports_400G_enabled=group.ports_400G_enabled,
            ports_200G_enabled=group.ports_200G_enabled,
            ports_100G_enabled=group.ports_100G_enabled,
        ))

    # 3. Stand-Alone Ports
    for sa in config.stand_alone_ports:
        db.add(StandalonePort(dut_id=dut_id, port_id=sa.id, speed=sa.speed))

    # 4. Link distribution
    for link_id, refs in link_distribution.items():
        for ref in refs:
            db.add(LinkPort(dut_id=dut_id, link_id=link_id, port_ref=ref))

    db.commit()
    return dut_id


def get_dut_raw(db: Session, dut_id: str) -> Optional[Dict[str, Any]]:
    """
    Load a DUT from the database and return it as the same dict structure
    the service layer expects:
        {
            "id":                str,
            "config":            DUTConfig,
            "link_distribution": Dict[str, List[str]],
            "runtime_ports":     Dict[int, Dict[int, int]],
        }
    Returns None if the DUT is not found.
    """
    dut = db.query(DUT).filter(DUT.id == dut_id).first()
    if dut is None:
        return None

    return _dut_to_dict(dut)


def list_duts_raw(db: Session) -> List[Dict[str, Any]]:
    """Return all DUTs as dicts."""
    duts = db.query(DUT).all()
    return [_dut_to_dict(d) for d in duts]


def delete_dut(db: Session, dut_id: str) -> bool:
    """Delete a DUT and all its child records. Returns True if it existed."""
    dut = db.query(DUT).filter(DUT.id == dut_id).first()
    if dut is None:
        return False
    db.delete(dut)
    db.commit()
    return True


# ─────────────────────────────────────────────
#  Runtime port operations
# ─────────────────────────────────────────────

def add_runtime_port(db: Session, dut_id: str, group_id: int, port_index: int, speed: int) -> None:
    """Insert a new runtime port row."""
    db.add(RuntimePort(
        dut_id=dut_id,
        group_id=group_id,
        port_index=port_index,
        speed=speed,
    ))
    db.commit()


def remove_runtime_port(db: Session, dut_id: str, group_id: int, port_index: int) -> None:
    """Delete a runtime port row."""
    db.query(RuntimePort).filter(
        RuntimePort.dut_id    == dut_id,
        RuntimePort.group_id  == group_id,
        RuntimePort.port_index == port_index,
    ).delete()
    db.commit()


def get_runtime_ports(db: Session, dut_id: str) -> Dict[int, Dict[int, int]]:
    """
    Return all active runtime ports for a DUT as:
        { group_id: { port_index: speed } }
    """
    rows = db.query(RuntimePort).filter(RuntimePort.dut_id == dut_id).all()
    result: Dict[int, Dict[int, int]] = {}
    for row in rows:
        result.setdefault(row.group_id, {})[row.port_index] = row.speed
    return result


def runtime_port_exists(db: Session, dut_id: str, group_id: int, port_index: int) -> bool:
    return db.query(RuntimePort).filter(
        RuntimePort.dut_id    == dut_id,
        RuntimePort.group_id  == group_id,
        RuntimePort.port_index == port_index,
    ).first() is not None


# ─────────────────────────────────────────────
#  Internal helpers
# ─────────────────────────────────────────────

def _dut_to_dict(dut: DUT) -> Dict[str, Any]:
    """Convert ORM DUT (with eagerly-loaded relationships) to service-layer dict."""
    from models import (
        DUTConfig, PortsGroupConfig, StandalonePortConfig
    )

    groups = [
        PortsGroupConfig(
            id=g.group_id,
            ports_number=g.ports_number,
            ports_1600G_enabled=g.ports_1600G_enabled,
            ports_800G_enabled=g.ports_800G_enabled,
            ports_400G_enabled=g.ports_400G_enabled,
            ports_200G_enabled=g.ports_200G_enabled,
            ports_100G_enabled=g.ports_100G_enabled,
        )
        for g in sorted(dut.groups, key=lambda x: x.group_id)
    ]

    sa_ports = [
        StandalonePortConfig(id=sa.port_id, speed=sa.speed)
        for sa in sorted(dut.standalone_ports, key=lambda x: x.port_id)
    ]

    # Rebuild link_distribution: link_id -> [ref, ref, ...]
    link_dist: Dict[str, List[str]] = {}
    for lp in dut.link_ports:
        link_dist.setdefault(lp.link_id, []).append(lp.port_ref)

    # Rebuild runtime_ports: group_id -> {port_index -> speed}
    runtime: Dict[int, Dict[int, int]] = {}
    for rp in dut.runtime_ports:
        runtime.setdefault(rp.group_id, {})[rp.port_index] = rp.speed

    return {
        "id":                dut.id,
        "config":            DUTConfig(ports_groups=groups, stand_alone_ports=sa_ports),
        "link_distribution": link_dist,
        "runtime_ports":     runtime,
    }
