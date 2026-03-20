"""
routes/duts.py — All API routes for DUT creation, port management, and visualization.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from database import get_db
import crud
from models import (
    AddPortRequest,
    DUTCreateRequest,
    DUTSummaryDTO,
    RemovePortRequest,
)
from services.dut_service import (
    add_port,
    build_dut_summary,
    remove_port,
)

router = APIRouter(prefix="/api/duts", tags=["DUTs"])


# ─────────────────────────────────────────────
#  DUT CRUD
# ─────────────────────────────────────────────

@router.post("", status_code=status.HTTP_201_CREATED)
def create_dut(payload: DUTCreateRequest, db: Session = Depends(get_db)) -> dict:
    """Import a new DUT from config JSON + link-distribution JSON."""
    dut_id = crud.create_dut(db, payload.dut_config, payload.link_distribution)
    return {"id": dut_id, "message": "DUT created successfully"}


@router.get("", response_model=List[DUTSummaryDTO])
def list_duts(db: Session = Depends(get_db)) -> List[DUTSummaryDTO]:
    """Return the full summary for every loaded DUT."""
    return [build_dut_summary(d) for d in crud.list_duts_raw(db)]


@router.get("/{dut_id}", response_model=DUTSummaryDTO)
def get_dut(dut_id: str, db: Session = Depends(get_db)) -> DUTSummaryDTO:
    """Return the full summary for a single DUT."""
    dut_data = _get_or_404(db, dut_id)
    return build_dut_summary(dut_data)


@router.delete("/{dut_id}", status_code=status.HTTP_200_OK)
def delete_dut(dut_id: str, db: Session = Depends(get_db)) -> dict:
    """Remove a DUT entirely."""
    if not crud.delete_dut(db, dut_id):
        raise HTTPException(status_code=404, detail=f"DUT '{dut_id}' not found")
    return {"message": f"DUT '{dut_id}' removed"}


# ─────────────────────────────────────────────
#  Runtime port operations
# ─────────────────────────────────────────────

@router.post("/{dut_id}/ports/add", response_model=DUTSummaryDTO)
def add_port_to_group(
    dut_id: str, req: AddPortRequest, db: Session = Depends(get_db)
) -> DUTSummaryDTO:
    """Dynamically add a port to a Ports Group at runtime."""
    dut_data = _get_or_404(db, dut_id)
    try:
        add_port(dut_data, req.group_id, req.port_index, req.speed)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    # Persist the new runtime port to the database
    crud.add_runtime_port(db, dut_id, req.group_id, req.port_index, req.speed)

    # Reload fresh state from DB and return
    return build_dut_summary(crud.get_dut_raw(db, dut_id))


@router.post("/{dut_id}/ports/remove", response_model=DUTSummaryDTO)
def remove_port_from_group(
    dut_id: str, req: RemovePortRequest, db: Session = Depends(get_db)
) -> DUTSummaryDTO:
    """Dynamically remove an active port from a Ports Group at runtime."""
    dut_data = _get_or_404(db, dut_id)
    try:
        remove_port(dut_data, req.group_id, req.port_index)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    crud.remove_runtime_port(db, dut_id, req.group_id, req.port_index)

    return build_dut_summary(crud.get_dut_raw(db, dut_id))


# ─────────────────────────────────────────────
#  Internal helpers
# ─────────────────────────────────────────────

def _get_or_404(db: Session, dut_id: str) -> dict:
    dut_data = crud.get_dut_raw(db, dut_id)
    if dut_data is None:
        raise HTTPException(status_code=404, detail=f"DUT '{dut_id}' not found")
    return dut_data
