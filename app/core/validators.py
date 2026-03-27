"""CNIC and other reusable validators."""

import re

from fastapi import HTTPException, status

CNIC_PATTERN = re.compile(r"^\d{5}-\d{7}-\d{1}$")


def validate_cnic(cnic: str) -> str:
    """Validate CNIC format (e.g. 35202-1234567-1). Raises 400 if invalid."""
    if not CNIC_PATTERN.match(cnic):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid CNIC format: '{cnic}'. Expected format: XXXXX-XXXXXXX-X (e.g. 35202-1234567-1)",
        )
    return cnic
