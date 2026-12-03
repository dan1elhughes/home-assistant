import unittest
from pathlib import Path

import yaml


class OfficeRiverTests(unittest.TestCase):
    def test_backup_reserve_follows_active_room(self):
        path = Path(__file__).parents[1] / "static/automations/active_room_office.yaml"
        automation = yaml.safe_load(path.read_text())[0]
        self.assertEqual(automation["trigger"], [{
            "platform": "state",
            "entity_id": "input_select.active_room",
        }])
        choice = automation["action"][0]["choose"][0]
        self.assertEqual(choice["conditions"], [{
            "condition": "state",
            "entity_id": "input_select.active_room",
            "state": "office",
        }])
        self.assertIn({
            "action": "switch.turn_on",
            "target": {"entity_id": "switch.river_2_max_backup_reserve_enabled"},
        }, choice["sequence"])
        self.assertIn({
            "action": "switch.turn_off",
            "target": {"entity_id": "switch.river_2_max_backup_reserve_enabled"},
        }, automation["action"][0]["default"])
