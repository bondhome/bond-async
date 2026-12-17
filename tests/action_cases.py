"""The actions the device and group tests send, and the request each must make.

Each case is (action, method, path under the device or group, JSON body).
"""

import pytest

from bond_async import Action, Direction

ACTION_CASES = [
    pytest.param(Action.turn_on(), "PUT", "actions/TurnOn", {}, id="turn_on"),
    pytest.param(Action.turn_off(), "PUT", "actions/TurnOff", {}, id="turn_off"),
    pytest.param(Action.open(), "PUT", "actions/Open", {}, id="open"),
    pytest.param(Action.tilt_open(), "PUT", "actions/TiltOpen", {}, id="tilt_open"),
    pytest.param(Action.close(), "PUT", "actions/Close", {}, id="close"),
    pytest.param(Action.tilt_close(), "PUT", "actions/TiltClose", {}, id="tilt_close"),
    pytest.param(Action.hold(), "PUT", "actions/Hold", {}, id="hold"),
    pytest.param(Action.set_speed(2), "PUT", "actions/SetSpeed", {"argument": 2}, id="set_speed"),
    pytest.param(Action.set_speed_belief(2), "PATCH", "state", {"speed": 2}, id="set_speed_belief"),
    pytest.param(Action.set_brightness_belief(2), "PATCH", "state", {"brightness": 2}, id="set_brightness_belief"),
    pytest.param(Action.set_power_state_belief(True), "PATCH", "state", {"power": 1}, id="set_power_state_belief"),
    pytest.param(Action.set_light_state_belief(False), "PATCH", "state", {"light": 0}, id="set_light_state_belief"),
    pytest.param(Action.turn_light_on(), "PUT", "actions/TurnLightOn", {}, id="turn_light_on"),
    pytest.param(Action.turn_light_off(), "PUT", "actions/TurnLightOff", {}, id="turn_light_off"),
    pytest.param(Action.set_brightness(50), "PUT", "actions/SetBrightness", {"argument": 50}, id="set_brightness"),
    pytest.param(
        Action.set_color_temperature(3000), "PUT", "actions/SetColorTemp", {"argument": 3000},
        id="set_color_temperature",
    ),
    pytest.param(
        Action.increase_color_temperature(100), "PUT", "actions/IncreaseColorTemp", {"argument": 100},
        id="increase_color_temperature",
    ),
    pytest.param(
        Action.decrease_color_temperature(100), "PUT", "actions/DecreaseColorTemp", {"argument": 100},
        id="decrease_color_temperature",
    ),
    pytest.param(
        Action.set_direction(Direction.FORWARD), "PUT", "actions/SetDirection", {"argument": 1},
        id="set_direction_forward",
    ),
    pytest.param(
        Action.set_direction(Direction.REVERSE), "PUT", "actions/SetDirection", {"argument": -1},
        id="set_direction_reverse",
    ),
    pytest.param(Action.set_flame(50), "PUT", "actions/SetFlame", {"argument": 50}, id="set_flame"),
    pytest.param(Action.set_position(50), "PUT", "actions/SetPosition", {"argument": 50}, id="set_position"),
    pytest.param(
        Action.increase_position(50), "PUT", "actions/IncreasePosition", {"argument": 50},
        id="increase_position",
    ),
    pytest.param(
        Action.decrease_position(50), "PUT", "actions/DecreasePosition", {"argument": 50},
        id="decrease_position",
    ),
]
