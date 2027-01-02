import unittest
from pathlib import Path

import yaml
from jinja2.nativetypes import NativeEnvironment


ROOT = Path(__file__).parents[1]

ZAPPI = "select.myenergi_zappi_charge_mode"
PLUG = "binary_sensor.wp22lxc_plug"
LOCATION = "device_tracker.wp22lxc_location"
BATTERY = "sensor.wp22lxc_battery"
TARGET = "input_number.zoe_charge_target"
OFF_PEAK = "binary_sensor.octopus_energy_electricity_15p0706167_2000050773706_off_peak"
FREE = "calendar.octopus_energy_a_fad3b08a_octoplus_free_electricity_session"

DEFAULTS = {
    PLUG: "off",
    LOCATION: "not_home",
    BATTERY: "50",
    TARGET: "80",
    OFF_PEAK: "off",
    FREE: "off",
    ZAPPI: "Stopped",
}


def is_number(value):
    try:
        float(value)
    except (TypeError, ValueError):
        return False
    return True


def has_value(value):
    return value not in (None, "", "unknown", "unavailable")


def condition_passes(condition, states):
    if condition["condition"] == "state":
        return states.get(condition["entity_id"]) == condition["state"]
    if condition["condition"] == "template":
        env = NativeEnvironment()
        env.globals["is_state"] = lambda entity, state: states.get(entity) == state
        env.globals["states"] = lambda entity: states.get(entity)
        env.globals["is_number"] = is_number
        env.globals["has_value"] = lambda entity: has_value(states.get(entity))
        return bool(env.from_string(condition["value_template"]).render())
    if condition["condition"] == "or":
        return any(condition_passes(item, states) for item in condition["conditions"])
    raise AssertionError(f"Unhandled condition: {condition}")


def run_actions(actions, states):
    for action in actions:
        if "choose" in action:
            sequence = action["default"]
            for branch in action["choose"]:
                if all(condition_passes(item, states) for item in branch["conditions"]):
                    sequence = branch["sequence"]
                    break
            return run_actions(sequence, states)
        if action.get("action") == "select.select_option":
            return action["data"]["option"]
    return None


class ZappiControlTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = ROOT / "static/automations/zappi.yaml"
        cls.automations = {
            item["alias"]: item for item in yaml.safe_load(path.read_text())
        }
        cls.control = cls.automations["Zappi control"]

    def option(self, **overrides):
        states = DEFAULTS | overrides
        if not all(condition_passes(item, states) for item in self.control["condition"]):
            return None
        return run_actions(self.control["action"], states)

    def test_triggers_on_zoe_state_not_on_own_output(self):
        self.assertEqual(self.control["trigger"], [{
            "platform": "state",
            "entity_id": [
                PLUG, LOCATION, BATTERY, TARGET, OFF_PEAK, FREE,
            ],
        }])

    def test_unavailable_plug_holds_current_mode(self):
        self.assertIsNone(self.option(**{PLUG: "unavailable", LOCATION: "home"}))

    def test_unavailable_location_holds_current_mode(self):
        self.assertIsNone(self.option(**{PLUG: "on", LOCATION: "unavailable", OFF_PEAK: "on"}))

    def test_unknown_plug_holds_current_mode(self):
        self.assertIsNone(self.option(**{PLUG: "unknown", LOCATION: "home", OFF_PEAK: "on"}))

    def test_zoe_at_home_off_peak_below_target_charges(self):
        self.assertEqual(
            self.option(**{PLUG: "on", LOCATION: "home", OFF_PEAK: "on"}),
            "Fast",
        )

    def test_zoe_at_home_free_session_below_target_charges(self):
        self.assertEqual(
            self.option(**{PLUG: "on", LOCATION: "home", FREE: "on"}),
            "Fast",
        )

    def test_zoe_at_home_peak_stops(self):
        self.assertEqual(
            self.option(**{PLUG: "on", LOCATION: "home"}),
            "Stopped",
        )

    def test_zoe_at_home_at_target_stops(self):
        self.assertEqual(
            self.option(**{PLUG: "on", LOCATION: "home", OFF_PEAK: "on", BATTERY: "80"}),
            "Stopped",
        )

    def test_zoe_at_home_with_unknown_battery_stops(self):
        self.assertEqual(
            self.option(**{PLUG: "on", LOCATION: "home", OFF_PEAK: "on", BATTERY: "unknown"}),
            "Stopped",
        )

    def test_zoe_plugged_away_from_home_is_fast(self):
        self.assertEqual(
            self.option(**{PLUG: "on", LOCATION: "not_home"}),
            "Fast",
        )

    def test_zoe_unplugged_is_fast(self):
        self.assertEqual(
            self.option(**{PLUG: "off", LOCATION: "home"}),
            "Fast",
        )

    def test_nothing_plugged_is_fast(self):
        self.assertEqual(self.option(), "Fast")


if __name__ == "__main__":
    unittest.main()
