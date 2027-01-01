import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import yaml
from jinja2.nativetypes import NativeEnvironment


CURTAINS = "cover.bedroom_curtains"
GROW_LIGHTS = "light.bedroom_bedroom_shelf_power_grow_lights"
POWER = "switch.bed_light_power"
BULB = "light.bedroom_lamp_right"
EVENT = "bedroom_bed_lamp_power_on"
FOLLOW_ALIAS = "Bedroom lights follow bedroom curtains"
LAMP_ALIAS = "Bedroom bed lamp off after power returns"


def as_timestamp(value, default=None):
    if value is None:
        return default
    return value.timestamp()


class BedroomMorningTests(unittest.TestCase):
    def setUp(self):
        path = Path(__file__).parents[1] / "static/automations/bedroom_morning.yaml"
        automations = {item["alias"]: item for item in yaml.safe_load(path.read_text())}
        self.automation = automations[FOLLOW_ALIAS]
        self.lamp = automations[LAMP_ALIAS]
        self.choose = self.automation["actions"][0]["choose"][0]
        self.open_actions = self.choose["sequence"]
        self.loop = self.lamp["actions"][0]["repeat"]
        self.positions = {CURTAINS: 0}
        self.powered_at = datetime(2027, 1, 1, 8, 0, tzinfo=timezone.utc)
        self.bulb_state = "unavailable"
        self.bulb_reported = None
        self.env = NativeEnvironment()
        self.env.globals.update(
            as_timestamp=as_timestamp,
            state_attr=lambda entity_id, attr: self.positions.get(entity_id),
        )

    def render(self, template, index=1):
        self.env.globals.update(
            states=SimpleNamespace(
                light=SimpleNamespace(bedroom_lamp_right=SimpleNamespace(
                    state=self.bulb_state, last_reported=self.bulb_reported,
                )),
                switch=SimpleNamespace(bed_light_power=SimpleNamespace(
                    last_changed=self.powered_at,
                )),
            ),
            repeat=SimpleNamespace(index=index),
        )
        return self.env.from_string(template).render()

    def test_triggers_are_unavailable_recovery_curtains_and_startup(self):
        self.assertEqual(self.automation["mode"], "restart")
        self.assertEqual(self.automation["triggers"], [
            {"trigger": "state", "entity_id": CURTAINS, "attribute": "current_position"},
            {"trigger": "state", "entity_id": GROW_LIGHTS,
             "from": ["unavailable", "unknown"]},
            {"trigger": "homeassistant", "event": "start"},
        ])

    def test_grow_lights_follow_curtain_position(self):
        template = self.choose["conditions"][0]["value_template"]
        for position, expected in [(0, False), (90, False), (91, True), (100, True)]:
            with self.subTest(position=position):
                self.positions[CURTAINS] = position
                self.assertEqual(self.render(template), expected)
        self.positions.clear()
        self.assertFalse(self.render(template))

    def test_grow_lights_turn_off_while_curtains_are_closed(self):
        self.assertEqual(self.choose["conditions"][0]["condition"], "template")
        self.assertEqual(self.automation["actions"][0]["default"], [
            {"action": "light.turn_off", "target": {"entity_id": GROW_LIGHTS}},
        ])

    def test_power_is_switched_on_and_a_bed_lamp_event_is_fired(self):
        self.assertEqual(self.open_actions[0], {
            "action": "light.turn_on", "target": {"entity_id": GROW_LIGHTS},
        })
        self.assertEqual(self.open_actions[1]["if"], [
            {"condition": "state", "entity_id": POWER, "state": "off"},
        ])
        self.assertEqual(self.open_actions[1]["then"], [
            {"action": "switch.turn_on", "target": {"entity_id": POWER}},
            {"event": EVENT},
        ])

    def test_lamp_retries_turning_the_bulb_off_until_it_answers(self):
        self.assertEqual(self.lamp["mode"], "single")
        self.assertEqual(self.lamp["triggers"], [
            {"trigger": "event", "event_type": EVENT},
        ])
        self.assertEqual(self.loop["sequence"], [
            {"action": "light.turn_off", "target": {"entity_id": BULB},
             "continue_on_error": True},
            {"delay": "00:00:05"},
        ])

    def test_lamp_loop_stops_when_the_bulb_answers_after_the_power_came_on(self):
        self.assertEqual(self.loop["until"][0]["condition"], "template")
        template = self.loop["until"][0]["value_template"]
        for state, reported, expected in [
            ("unavailable", None, False),
            ("on", self.powered_at + timedelta(seconds=5), False),
            ("off", self.powered_at - timedelta(seconds=3600), False),
            ("off", self.powered_at, False),
            ("off", self.powered_at + timedelta(seconds=5), True),
        ]:
            with self.subTest(state=state, reported=reported):
                self.bulb_state = state
                self.bulb_reported = reported
                self.assertEqual(self.render(template, index=1), expected)

    def test_lamp_gives_up_after_twelve_attempts(self):
        template = self.loop["until"][0]["value_template"]
        self.bulb_state = "on"
        self.bulb_reported = None
        for index, expected in [(1, False), (11, False), (12, True)]:
            with self.subTest(index=index):
                self.assertEqual(self.render(template, index=index), expected)


if __name__ == "__main__":
    unittest.main()
