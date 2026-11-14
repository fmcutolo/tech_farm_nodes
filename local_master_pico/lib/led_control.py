from machine import Pin
from timersmanager import TimersManager

led = Pin(22, Pin.OUT)
#led = Pin("LED", Pin.OUT)  # on board LED

def led_on():
    led.on()

def led_off():
    led.off()
ON_STATE = 0
OFF_STATE = 1
CYCLE_STATE = 2
led_state = ON_STATE

module_timers = TimersManager()
module_timers.Start("led_on", 250) 
module_timers.Start("led_off", 250)
module_timers.Start("led_cycle", 3000) 
led_mode = 1
cycle_counter = led_mode
def led_messages():
    global led_state, cycle_counter

    if led_state == ON_STATE:
        if module_timers.Expired("led_on"):
            led.off()
            module_timers.ReStart("led_off")
            led_state = OFF_STATE

    elif led_state == OFF_STATE:
        if module_timers.Expired("led_off"):
            cycle_counter -= 1
            if (cycle_counter == 0):
                cycle_counter = led_mode
                module_timers.ReStart("led_cycle")
                led_state = CYCLE_STATE
            else:
                led.on()
                module_timers.ReStart("led_on")
                led_state = ON_STATE

    else:  # must be cycle state
        if module_timers.Expired("led_cycle"):
            led.on()
            module_timers.ReStart("led_on")
            led_state = ON_STATE


    return 0

def led_set_mode(mode):
    global led_mode
    led_mode = mode

