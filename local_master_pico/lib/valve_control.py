from machine import Pin
from time import time,sleep_ms,sleep
from timersmanager import TimersManager


module_timers = TimersManager()
class Valve:
    DEFAULT_PULSE_WIDTH_IN_MSEC = 10
    def __init__(self, pulse_duration_in_ms = DEFAULT_PULSE_WIDTH_IN_MSEC, in1=14, in2=15):
        self.IN1 = Pin(in1, Pin.OUT, value=0)
        self.IN2 = Pin(in2, Pin.OUT, value=0)
        self.state = "IDLE"
        self.pulse_duration_in_ms = pulse_duration_in_ms
        module_timers.Start("pulse_on", self.pulse_duration_in_ms)

    def control_on(self):
        self.state = "START_ON_PULSE_STATE"
        print("Valve_on--- flowing")

    def control_off(self):
        self.state = "START_OFF_PULSE_STATE"
        print("Valve_off--- no flow")

    def process(self):
        if self.state == "IDLE":
            pass

        elif self.state == "START_ON_PULSE_STATE":
            module_timers.ReStart("pulse_on")
            self.IN2.value(0)
            self.IN1.value(1)
            self.state = "PULSING_STATE"

        elif self.state == "START_OFF_PULSE_STATE":
            module_timers.ReStart("pulse_on")
            self.IN2.value(1)
            self.IN1.value(0)
            self.state = "PULSING_STATE"

        elif self.state == "PULSING_STATE":
            if module_timers.Expired("pulse_on"):
                self.IN2.value(0)
                self.IN1.value(0)
                self.state = "IDLE"
    
    def positive_pulse_blocking(self,duration_ms = DEFAULT_PULSE_WIDTH_IN_MSEC):
        self.IN2.value(0)
        self.IN2.value(1)
        sleep_ms(duration_ms)
        self.IN1.value(0)

    def negative_pulse_blocking(self,duration_ms = DEFAULT_PULSE_WIDTH_IN_MSEC):
        self.IN1.value(0)
        self.IN2.value(1)
        sleep_ms(duration_ms)
        self.IN2.value(0)

