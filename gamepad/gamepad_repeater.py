from json_classes.json_loader import JsonLoader
from input_classes.input_collection import InputCollection
from input_classes.input import Input
from gamepad.gamepad_to_vg_mapper import GamepadToVGamepadMapper
from gamepad.gamepad_super import GamepadSuper
from input_classes.input_type import Type
from configuration_manager.config_manager import ConfigManager
import time
import random

BUTTON_DOWN = 0
BUTTON_UP = 1

class GamepadRepeater(GamepadSuper):
    def __init__(self, vg: object, config: ConfigManager):
        super().__init__(config)
        self.gamepad = vg.VX360Gamepad()
        #gamepad_name = self.config.get("gamepad.name")
        self.mapper = GamepadToVGamepadMapper(vg, config)
        
        inputs_file = f"{self.config.get('paths.recording_folder_location')}/{self.config.get('gamepad.name')}_inputs.json"

        loader = JsonLoader(inputs_file)
        loader.load()
        self.inputs = InputCollection(loader.getInputs())
        self.time_for_waiting = self.config.get("repetition.busy_waiting_time")
        self.time_offset = self.config.get("repetition.offset")

    def _initialize(self):
        self.iterator = self.inputs.get_iterator()

    def replay(self):
        self._initialize()
        
        if not self.iterator:
            raise SystemError("No inputs to iterate to")
        
        timestamp_shift_range = (-0.5 * self.time_offset, 0.5 * self.time_offset)
        start_time = time.perf_counter()

        while self.iterator.hasNext():
            input = self.iterator.next()
            target_time = _apply_shift(start_time + input.timestamp, *timestamp_shift_range, time.perf_counter() + 0.001, 31557600.0)
            time_remaining = target_time - time.perf_counter()
            if time_remaining > self.time_for_waiting: # If more that this time remaining (2ms)
                time.sleep(max(0, time_remaining - self.time_for_waiting)) # Sleep most of it

            while time.perf_counter() < target_time:
                pass

            self._execute_input(input)


    def _execute_input(self, input: Input):
        if input.type == Type.BUTTON:       
            self._execute_button(input)
        elif input.type == Type.AXIS:
            self._execute_axis(input)

        self.gamepad.update()

    def _execute_button(self, input: Input):
        if input.value == BUTTON_DOWN:
            self.gamepad.press_button(self.mapper.map_input(input))
            print(f"Button {input.id} pressed")
        elif input.value == BUTTON_UP:
            self.gamepad.release_button(self.mapper.map_input(input))
            print(f"Button {input.id} released")
        


    def _execute_axis(self, input: Input):
        value = self.mapper.map_input(input)
        dead_zone_range = (-0.5 * self.mapper.dead_zone, 0.5 * self.mapper.dead_zone)

        if self._is_left_stick(input):
            x, y = value
            if not _is_axis_extreme(x): x = _apply_shift(x, *dead_zone_range, -1, 1)
            if not _is_axis_extreme(y): y = _apply_shift(y, *dead_zone_range, -1, 1)
            self.gamepad.left_joystick_float(x_value_float=x, y_value_float=y)
        elif self._is_right_stick(input):
            x, y = value
            if not _is_axis_extreme(x): x = _apply_shift(x, *dead_zone_range, -1, 1)
            if not _is_axis_extreme(y): y = _apply_shift(y, *dead_zone_range, -1, 1)
            self.gamepad.right_joystick_float(x_value_float=x,y_value_float=y)
        elif self._is_left_trigger(input):
            if not _is_axis_extreme(value): value = _apply_shift(value, *dead_zone_range, -1, 1)
            self.gamepad.left_trigger_float(value)
        elif self._is_right_trigger(input):
            if not _is_axis_extreme(value): value = _apply_shift(value, *dead_zone_range, -1, 1)
            self.gamepad.right_trigger_float(value)


def _apply_shift(input: float, shift_a: float, shift_b: float, output_min: float = -1, output_max: float = 1) -> float:
    return max(min(input + random.uniform(shift_a, shift_b), output_max), output_min)


def _is_axis_extreme(input: float) -> bool:
    return input == 0.0 or input == 1.0 or input == -1.0
