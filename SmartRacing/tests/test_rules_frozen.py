import re, os
from core import rules

DOC = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs", "RULES_FROZEN.md")).read()


def test_document_mentions_every_frozen_value():
    assert "100 units" in DOC and rules.MAX_FUEL == 100
    assert rules.REFUEL_MAX == 40 and "40 units" in DOC
    assert rules.STOP_TIME == 3.0 and "3 s" in DOC
    assert rules.MAX_NITRO == 3 and rules.NITRO_MULT == 1.5 and rules.NITRO_DURATION == 4.0 and rules.NITRO_FUEL_MULT == 2.0
    assert rules.POINTS == (25, 18, 15, 12, 10, 8, 6, 4, 2, 1) and "25-18-15-12-10-8-6-4-2-1" in DOC
    assert rules.OIL_DURATION == 20 and rules.SPEED_DURATION == 15 and rules.STATION_DURATION == 30 and rules.NITRO_BONUS_DURATION == 25


def test_preset_table_matches_code():
    for name, w in rules.PRESETS.items():
        row = re.search(rf"\| {name} \|([^|]*)\|([^|]*)\|([^|]*)\|([^|]*)\|([^|]*)\|", DOC)
        assert row, name
        assert tuple(float(x) for x in row.groups()) == w
