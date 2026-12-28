import unittest
from pathlib import Path

import yaml


ROOT = Path(__file__).parents[1]

HALLWAY_SENSOR = "binary_sensor.hallway_motion_sensors"
HALLWAY_LIGHT = "light.hallway_lights"

NIGHT = [{
    "condition": "or",
    "conditions": [
        {"condition": "sun", "after": "sunset"},
        {"condition": "time", "before": "08:00:00"},
    ],
}]
DAY = [{"condition": "not", "conditions": NIGHT}]


class AutomaticLightsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = ROOT / "dist/automations/automatic_lights.yaml"
        cls.automations = {
            item["alias"]: item for item in yaml.safe_load(path.read_text())
        }

    def automation(self, alias):
        self.assertIn(alias, self.automations)
        return self.automations[alias]

    def test_night_window_is_after_sunset_until_eight(self):
        on = self.automation("Hallway automatic lights on")
        choose = on["action"][0]["choose"]
        self.assertEqual(choose[0]["conditions"], NIGHT)

    def test_night_brightness_is_five_percent(self):
        on = self.automation("Hallway automatic lights on")
        choose = on["action"][0]["choose"]
        self.assertEqual(choose[0]["sequence"], [{
            "action": "light.turn_on",
            "target": {"entity_id": HALLWAY_LIGHT},
            "data": {"brightness_pct": 5},
        }])

    def test_day_brightness_is_full_by_default(self):
        on = self.automation("Hallway automatic lights on")
        self.assertEqual(on["action"][0]["default"], [{
            "action": "light.turn_on",
            "target": {"entity_id": HALLWAY_LIGHT},
            "data": {"brightness_pct": 100},
        }])

    def test_off_two_minutes_after_motion_clears_at_night(self):
        off = self.automation("Hallway automatic lights off at night")
        self.assertEqual(off["trigger"], [{
            "platform": "state", "entity_id": HALLWAY_SENSOR,
            "to": "off", "for": {"minutes": 2},
        }])
        self.assertEqual(off["condition"], [
            {"condition": "state", "entity_id": HALLWAY_SENSOR, "state": "off"},
        ] + NIGHT)

    def test_off_five_minutes_after_motion_clears_during_the_day(self):
        off = self.automation("Hallway automatic lights off during the day")
        self.assertEqual(off["trigger"], [{
            "platform": "state", "entity_id": HALLWAY_SENSOR,
            "to": "off", "for": {"minutes": 5},
        }])
        self.assertEqual(off["condition"], [
            {"condition": "state", "entity_id": HALLWAY_SENSOR, "state": "off"},
        ] + DAY)

    def test_single_off_automation_is_replaced_by_the_split_pair(self):
        self.assertNotIn("Hallway automatic lights off", self.automations)

    def test_garden_turns_on_only_at_night(self):
        on = self.automation("Garden automatic lights on")
        self.assertEqual(on["condition"], NIGHT)
        self.assertEqual(on["action"], [{
            "action": "light.turn_on",
            "target": {"entity_id": "light.garden_lighting"},
        }])

    def test_garden_off_at_night_requires_all_triggers_clear(self):
        off = self.automation("Garden automatic lights off at night")
        delay = "{{ states('input_datetime.garden_off_delay_night') }}"
        self.assertEqual(off["trigger"], [
            {"platform": "state", "entity_id": "binary_sensor.back_door_opening",
             "to": "off", "for": delay},
            {"platform": "state", "entity_id": "binary_sensor.garden_person_detected",
             "to": "off", "for": delay},
        ])
        self.assertEqual(off["condition"], [
            {"condition": "state", "entity_id": "binary_sensor.back_door_opening",
             "state": "off"},
            {"condition": "state", "entity_id": "binary_sensor.garden_person_detected",
             "state": "off"},
        ] + NIGHT)

    def test_garden_has_no_daytime_off_automation(self):
        self.assertNotIn("Garden automatic lights off during the day", self.automations)

    def test_downstairs_bathroom_follows_the_same_windows(self):
        night_off = self.automation("Downstairs bathroom automatic lights off at night")
        self.assertEqual(
            night_off["trigger"][0]["for"],
            "{{ states('input_datetime.downstairs_bathroom_off_delay_night') }}",
        )
        day_off = self.automation("Downstairs bathroom automatic lights off during the day")
        self.assertEqual(
            day_off["trigger"][0]["for"],
            "{{ states('input_datetime.downstairs_bathroom_off_delay_day') }}",
        )
