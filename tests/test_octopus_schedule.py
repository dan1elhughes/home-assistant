import re
from datetime import datetime
from pathlib import Path

from jinja2 import Environment


ID3_SENSOR = "binary_sensor.octopus_energy_00000000_0002_4000_8020_00000008191c_intelligent_dispatching"
ZOE_SENSOR = "binary_sensor.octopus_energy_00000000_0002_4000_8020_00000011612f_intelligent_dispatching"


def render_schedule(dispatches):
    source = Path(__file__).parents[1] / "src/dashboard_sections.tpl"
    card = source.read_text().split("title: Octopus schedule", 1)[1]
    template = re.search(r"{% raw %}(.*?){% endraw %}", card, re.DOTALL)[1]
    env = Environment()
    env.filters["as_datetime"] = datetime.fromisoformat
    return env.from_string(template).render(
        state_attr=lambda entity, attribute: dispatches.get(entity, {}).get(attribute),
        now=lambda: datetime.fromisoformat("2026-11-25T14:00:00+00:00"),
    ).strip()


def test_shows_id3_dispatch_when_zoe_sensor_is_missing():
    dispatches = {ID3_SENSOR: {"planned_dispatches": [{
        "start": "2026-11-25T15:30:00+00:00",
        "end": "2026-11-25T16:00:00+00:00",
        "charge_in_kwh": -3.187,
        "source": "SMART",
    }]}}
    assert render_schedule(dispatches) == "- ID3 · 15:30 – 16:00: **🕐 Scheduled** 3.2 kWh"


def test_shows_zoe_dispatch():
    dispatches = {ZOE_SENSOR: {"planned_dispatches": [{
        "start": "2026-11-25T15:30:00+00:00",
        "end": "2026-11-25T16:00:00+00:00",
        "charge_in_kwh": -3.187,
        "source": "SMART",
    }]}}
    assert render_schedule(dispatches) == "- Zoe · 15:30 – 16:00: **🕐 Scheduled** 3.2 kWh"


def test_shows_empty_schedule_when_both_sensors_have_no_dispatch_data():
    assert render_schedule({ID3_SENSOR: {}, ZOE_SENSOR: {}}) == "No scheduled dispatch"
