"""
db_models.py — SQLAlchemy ORM table definitions.

Schema overview
───────────────
  duts                 One row per imported DUT.
  ports_groups         One row per Ports Group inside a DUT.
  standalone_ports     One row per Stand-Alone Port inside a DUT.
  link_ports           One row per port-reference inside a link (the distribution map).
  runtime_ports        One row per dynamically added port (mutable at runtime).

All foreign keys cascade on delete so removing a DUT cleans up every child row.
"""

from sqlalchemy import (
    Column, ForeignKey, Integer, String, UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import relationship

from database import Base


class DUT(Base):
    __tablename__ = "duts"

    id = Column(String, primary_key=True)

    # Relationships — cascade delete to all child tables
    groups           = relationship("PortsGroup",      back_populates="dut", cascade="all, delete-orphan")
    standalone_ports = relationship("StandalonePort",  back_populates="dut", cascade="all, delete-orphan")
    link_ports       = relationship("LinkPort",        back_populates="dut", cascade="all, delete-orphan")
    runtime_ports    = relationship("RuntimePort",     back_populates="dut", cascade="all, delete-orphan")


class PortsGroup(Base):
    __tablename__ = "ports_groups"

    pk          = Column(Integer, primary_key=True, autoincrement=True)
    dut_id      = Column(String, ForeignKey("duts.id", ondelete="CASCADE"), nullable=False)
    group_id    = Column(Integer, nullable=False)   # the "id" field from the config JSON
    ports_number = Column(Integer, nullable=False)

    # Bit arrays stored as PostgreSQL integer arrays (one element per port slot)
    ports_1600G_enabled = Column(ARRAY(Integer), nullable=False)
    ports_800G_enabled  = Column(ARRAY(Integer), nullable=False)
    ports_400G_enabled  = Column(ARRAY(Integer), nullable=False)
    ports_200G_enabled  = Column(ARRAY(Integer), nullable=False)
    ports_100G_enabled  = Column(ARRAY(Integer), nullable=False)

    dut = relationship("DUT", back_populates="groups")

    __table_args__ = (
        UniqueConstraint("dut_id", "group_id", name="uq_dut_group"),
    )


class StandalonePort(Base):
    __tablename__ = "standalone_ports"

    pk      = Column(Integer, primary_key=True, autoincrement=True)
    dut_id  = Column(String, ForeignKey("duts.id", ondelete="CASCADE"), nullable=False)
    port_id = Column(Integer, nullable=False)   # the "id" field from the config JSON
    speed   = Column(Integer, nullable=False)

    dut = relationship("DUT", back_populates="standalone_ports")

    __table_args__ = (
        UniqueConstraint("dut_id", "port_id", name="uq_dut_sa_port"),
    )


class LinkPort(Base):
    """
    One row = one port reference inside one link for one DUT.
    The reference string (e.g. "ports_groups[0].ports_number[2]") is stored
    as-is; the service layer parses it when building responses.
    """
    __tablename__ = "link_ports"

    pk       = Column(Integer, primary_key=True, autoincrement=True)
    dut_id   = Column(String, ForeignKey("duts.id", ondelete="CASCADE"), nullable=False)
    link_id  = Column(String, nullable=False)   # e.g. "1", "2", …
    port_ref = Column(String, nullable=False)   # reference string

    dut = relationship("DUT", back_populates="link_ports")


class RuntimePort(Base):
    """
    Tracks which port slots have been dynamically added at runtime
    and at what speed.  Removed ports are deleted from this table.
    """
    __tablename__ = "runtime_ports"

    pk         = Column(Integer, primary_key=True, autoincrement=True)
    dut_id     = Column(String, ForeignKey("duts.id", ondelete="CASCADE"), nullable=False)
    group_id   = Column(Integer, nullable=False)
    port_index = Column(Integer, nullable=False)
    speed      = Column(Integer, nullable=False)

    dut = relationship("DUT", back_populates="runtime_ports")

    __table_args__ = (
        UniqueConstraint("dut_id", "group_id", "port_index", name="uq_runtime_port"),
    )
