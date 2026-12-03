import json
import unittest
from pathlib import Path

import yaml


ROOT = Path(__file__).parents[1]
LIGHT = "light.front_lights"
SENSOR = "binary_sensor.doorbell_person"


class FrontLightsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = ROOT / "static/automations/front_lights.yaml"
        cls.automations = {
            item["alias"]: item for item in yaml.safe_load(path.read_text())
        }

    def test_sensor_recovery_does_not_start_clear_timer(self):
        automation = self.automations["Front lights automatic lights off"]
        self.assertEqual(automation["trigger"], [{
            "platform": "state", "entity_id": SENSOR,
            "from": "on", "to": "off", "for": {"minutes": 5},
        }])

    def test_clear_can_turn_off_lights_after_sunrise(self):
        automation = self.automations["Front lights automatic lights off"]
        self.assertEqual(automation["condition"], [{
            "condition": "state", "entity_id": SENSOR, "state": "off",
        }])
        self.assertEqual(automation["action"][0].get("default"), [{
            "action": "light.turn_off", "target": {"entity_id": LIGHT},
        }])

    def test_only_evening_clear_returns_to_thirty_percent(self):
        automation = self.automations["Front lights automatic lights off"]
        choices = automation["action"][0].get("choose", [])
        self.assertEqual(len(choices), 1)
        self.assertEqual(choices[0]["conditions"], [
            {"condition": "sun", "after": "sunset"},
            {"condition": "time", "before": "23:30:00"},
        ])
        self.assertEqual(choices[0]["sequence"], [{
            "action": "light.turn_on", "target": {"entity_id": LIGHT},
            "data": {"brightness_pct": 30},
        }])

    def test_person_only_turns_on_lights_at_night(self):
        automation = self.automations["Front lights automatic lights on"]
        self.assertEqual(automation["condition"], [{
            "condition": "state", "entity_id": "sun.sun",
            "state": "below_horizon",
        }])
        self.assertEqual(automation["action"], [{
            "action": "light.turn_on", "target": {"entity_id": LIGHT},
            "data": {"brightness_pct": 100},
        }])

    def test_sunset_sets_evening_level(self):
        automation = self.automations["Front lights automatic lights on at sunset"]
        self.assertEqual(automation["trigger"], [{
            "platform": "sun", "event": "sunset",
        }])
        self.assertEqual(automation["action"], [{
            "action": "light.turn_on", "target": {"entity_id": LIGHT},
            "data": {"brightness_pct": 30},
        }])

    def test_scheduled_shutoffs_are_unconditional(self):
        for alias, trigger in [
            ("Front lights automatic lights off at 23:30:00",
             {"platform": "time", "at": "23:30:00"}),
            ("Front lights automatic lights off at sunrise",
             {"platform": "sun", "event": "sunrise"}),
        ]:
            with self.subTest(alias=alias):
                automation = self.automations.get(alias)
                self.assertIsNotNone(automation)
                self.assertEqual(automation["trigger"], [trigger])
                self.assertFalse(automation.get("condition"))
                self.assertEqual(automation["action"], [{
                    "action": "light.turn_off",
                    "target": {"entity_id": LIGHT},
                }])

    def test_front_lights_are_not_also_generated(self):
        data = json.loads((ROOT / "data.json").read_text())
        self.assertFalse(any(
            entry["light"] == LIGHT for entry in data["automatic_lights"]
        ))
