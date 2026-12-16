from time import sleep, ticks_ms, ticks_diff
from machine import Pin
from time import ticks_ms, ticks_diff
import onewire
import ds18x20
from timersmanager import TimersManager

module_timers = TimersManager()
class Temperature:
    def __init__(self, expected, gpio_pin=7):
        self.expected = expected
        self.sensor = ds18x20.DS18X20(onewire.OneWire(Pin(gpio_pin)))
        self.roms = self.sensor.scan()
        self.results = {}
        for rom in self.roms:
            print(f"sensor id: {rom.hex()}")
        self.sensor.convert_temp()
        module_timers.Start("temperature",1000) 
    

    def state_machine(self):
        if module_timers.Expired("temperature"):
            module_timers.ReStart("temperature")

            for key, value in self.expected.items():
                temp = self.sensor.read_temp(bytearray.fromhex(value))
                self.results[key] = temp 

            self.sensor.convert_temp()

    def get_cached_temperatures(self) -> dict:
        return self.results

    def look_for_temperature_sensors(self) -> tuple:
        number_of_sensors_found = 0
        if len(self.expected) == 0:
            return number_of_sensors_found, "No temperature sensors expected on this board"

        if len(self.roms) == 0:
            return number_of_sensors_found, "Did not discover any temperature sensors on this board"

        result = ""
        for key,value in self.expected.items():
            print(f"Looking for {key} sensor...", end=" ")    
            for rom in self.roms:
                if rom == bytearray.fromhex(value): # turn string into byte array for comparison.
                    result = "Found it!"
                    number_of_sensors_found += 1
                    break
                else:
                    result = "Not Found!"    

            print(result)

        return number_of_sensors_found, "normal return"

