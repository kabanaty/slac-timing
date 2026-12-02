"""Offline tests for EventDefinition._create_mask_map.

The soft IOC used in tests/event_definition/ reads "" as None, so blank
PNBN names can only be exercised by mocking the batch reads.
"""

from unittest.mock import patch

import pytest

from slac_timing.buffer import ReservationError
from slac_timing.event_definition import EventDefinition
from slac_timing.pvs import IndexedPVGroup


def _edef():
    # Passing number skips reservation, so no PVs are touched.
    return EventDefinition(
        name="name", user="user", n_measurements=1, beamcode=1, number=1
    )


def _patch_reads(names, positions):
    def get_many(self, **kwargs):
        return list(names if self.pvnames[0].endswith(":NAME") else positions)

    return patch.object(IndexedPVGroup, "get_many", get_many)


def test_blank_names_are_not_timeouts():
    names = ["TS1", "", "pockcel_perm"]
    positions = ["32", "21", "83"]
    with _patch_reads(names, positions):
        mask_map = _edef()._create_mask_map()
    assert mask_map["TS1"] == 32
    assert mask_map["pockcel_perm"] == 83


def test_none_name_is_timeout():
    names = ["TS1", None, ""]
    positions = ["32", "21", "22"]
    with _patch_reads(names, positions):
        with pytest.raises(ReservationError) as e:
            _edef()._create_mask_map()
    assert str(e.value) == "PV timed out.\npv=PNBN:SYS0:2:NAME, value=None"


def test_no_masks_skips_pnbn_read():
    e = _edef()
    with patch.object(e, "_create_mask_map") as create, patch.object(
        IndexedPVGroup, "__getitem__"
    ) as getitem, patch("slac_timing.event_definition.time.sleep"):
        getitem.return_value.put.return_value = 1
        e._set_masks("inclusion", [])
    create.assert_not_called()
