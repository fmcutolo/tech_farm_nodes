from time import sleep, ticks_ms, ticks_diff
#import network
#from credentials import WIFI_SSID, WIFI_PASSWORD
#import socket
from udp_post import post, initialize_udp_post, close_udp_post, check_commands, send_command_ack, close_command_socket
from machine import Pin
from water_storage import save_total_pulses, load_total_pulses
from timersmanager import TimersManager
from led_control import led_messages, led_on, led_off, led_set_mode
from power.tools_power import GetVsys
from valve_control import Valve
from temperature import Temperature
# ****************************  MAIN LOOP  *********************************

def led_state_error_mode():
    led_on()

#led = Pin("LED", Pin.OUT)  # on board LED

# Interrupt Service Routine
def edge_isr(pin):
    global total_pulses
    total_pulses += 1

def initialize_edge_isr():
# Interrupt on rising edge
    input_pin = Pin(12, Pin.IN, Pin.PULL_DOWN)
    input_pin.irq(trigger=Pin.IRQ_RISING, handler=edge_isr)

def convert_to_gallons(total_pulses):
    return total_pulses / PULSES_PER_GALLON

def save_if_changed():
    global last_saved_total_pulses

    current_pulses = total_pulses
    if current_pulses != last_saved_total_pulses:
        save_total_pulses(current_pulses)
        last_saved_total_pulses = current_pulses

def post_if_changed(message):
    global last_posted_pulses, last_posted_flow_rate

    current_pulses = total_pulses
    if (current_pulses != last_posted_pulses) or (last_posted_flow_rate is None) or (abs(flow_rate - last_posted_flow_rate) > FLOW_RATE_TOLERANCE):
        current_gallons = convert_to_gallons(current_pulses)
        print("POST starting:", message, ticks_ms())
        payload["meter_id"]      = METER_ID
        payload["total_gallons"] = current_gallons
        payload["total_pulses"]  = total_pulses
        payload["flow_rate"]     = flow_rate
        post(payload, led_state_error_mode)
        print("POST finished:", message, ticks_ms())   
        print()

        last_posted_pulses = current_pulses
        last_posted_flow_rate = flow_rate

def reset_meter_pulse_count():
    global total_pulses, last_saved_total_pulses, last_total_gallons, last_posted_pulses, flow_rate, last_posted_flow_rate, last_drip
    total_pulses = 0
    last_saved_total_pulses = 0
    last_total_gallons = 0
    last_posted_pulses = 0
    flow_rate = 0 
    last_posted_flow_rate = None
    last_drip = 0
    save_total_pulses(0)

DRY_STATE = 1
WET_STATE = 2
state = DRY_STATE
def flow_detection_state_machine():
    global state, last_drip

    if state == DRY_STATE:
        if total_pulses > last_drip:
            state = WET_STATE
            last_drip = total_pulses
            led_set_mode(2)
            post({"meter_id":METER_ID, "flow_detector":"wet"}, led_state_error_mode)
            print("Going to: WET_STATE")

    elif state == WET_STATE:
        if total_pulses == last_drip:
            state = DRY_STATE
            led_set_mode(1)
            post({"meter_id":METER_ID, "flow_detector":"dry"}, led_state_error_mode)
            print("Going to: DRY_STATE")
        else:
            last_drip = total_pulses

expected_temp_sensors = {  "board":   "28ff2997b117058e",
                           "outdoor": "28ff0ad4b117040e"
                        }

temperatures = Temperature(expected_temp_sensors)
number_of_sensors, message = temperatures.look_for_temperature_sensors()
if number_of_sensors == len(expected_temp_sensors):
    print("Expected sensors found")
else:
    print(f"Found {number_of_sensors} temperature sensor(s), expected {len(expected_temp_sensors)}")    





led_on()        
sleep(2)

total_pulses = load_total_pulses()
PULSES_PER_GALLON = 450 * 3.78541   # (450 pulses/Liter) (3.78541 Liters/Gallon) 
print("Initializing total_pulses: ",total_pulses)
total_gallons = total_pulses / PULSES_PER_GALLON
last_saved_total_pulses = total_pulses
last_drip = total_pulses
last_posted_pulses = None
last_posted_flow_rate = None

PULSES_PER_GALLON = 450 * 3.78541   # (450 pulses/Liter) (3.78541 Liters/Gallon) 

initialize_udp_post()
METER_ID = "meter_1"
SESSION_ID = "ss1"
debug_string = "no errors"
packet_number = 0
payload = {
    "meter_id": METER_ID,
    "session_id": SESSION_ID,
    "total_gallons": packet_number,
    "flow_rate": 1,
    "total_pulses":2, #  for debug only
    "debug_string":debug_string
}

initialize_edge_isr()
last_total_gallons = total_gallons
last_flow_time = ticks_ms()
flow_rate = 0.0
last_flow_rate = 0.0
FLOW_RATE_TOLERANCE = 0.01

module_timers = TimersManager()
module_timers.Start("post_it",3000)  
module_timers.Start("flow_rate",60000)  
module_timers.Start("tester",15000)  
module_timers.Start("flow_detection",1000) 
module_timers.Start("heartbeat", 10000) 

voltage = GetVsys()
post({"meter_id" : METER_ID, "heartbeat":"1"}, led_state_error_mode)

valve1 = Valve()

# ****************************  MAIN LOOP  ********************************* 
try:
    while True:
        led_messages()   # led state machine
        valve1.process() # valve state machine
        temperatures.state_machine()

        if  module_timers.Expired("flow_rate"):
            module_timers.ReStart("flow_rate")   # Calculate flow rate every 60 seconds
            now = ticks_ms()
            total_gallons = convert_to_gallons(total_pulses)
            elapsed_ms = ticks_diff(now, last_flow_time)
            gallons_measured = total_gallons - last_total_gallons
            flow_rate = gallons_measured * 60000 / elapsed_ms
            print("60sec: Elapsed ms=", elapsed_ms, "  Gallons=", gallons_measured, "  GPM=", flow_rate)
            last_total_gallons = total_gallons
            last_flow_time = now
            post_if_changed("60secPost:")

        if module_timers.Expired("post_it"):
            module_timers.ReStart("post_it")
            save_if_changed()
            post_if_changed("3secPost:")

        if module_timers.Expired("flow_detection"):
            module_timers.ReStart("flow_detection")
            flow_detection_state_machine()

        if module_timers.Expired("heartbeat"):
            module_timers.ReStart("heartbeat")
            voltage = GetVsys()
            debug_string = f"vsys voltage: {voltage} V"
            temps = temperatures.get_cached_temperatures()
            print(f"\ntemperaturesx: {temps}")
            print("debug_string: ",debug_string)
            print("sending heartbeat")
            post({
                    "meter_id": METER_ID, 
                    "heartbeat":"1",
                    "temperatures" : temps 
                    }, 
                    led_state_error_mode)
            post({
                    "meter_id"    : METER_ID, 
                    "message_type": "diagnostics",
                    "vsys_voltage": "4.6",
                    "wifi_rssi"   : -97
                    }, 
                    led_state_error_mode)

        command = check_commands()
        if command is not None:
            print("Command received:", command)
            if command == "RESET_PULSES":
                reset_meter_pulse_count()
                print("Sending: Reset command acknowledged")
                send_command_ack("RESET_OK")

            elif command == "OPEN_VALVE":
                print("OPEN_VALVE command received")
                valve1.control_on()
                send_command_ack("VALVE_OPEN_OK")

            elif command == "CLOSE_VALVE":
                print("CLOSE_VALVE command received")
                valve1.control_off()
                send_command_ack("VALVE_CLOSE_OK")                

except KeyboardInterrupt:
    print("\nCtrl+C received - stopping program")

finally:
    print("Cleaning up resources, turning led off")
    led_off()
    print("Cleaning up resources")
    close_udp_post() 
    close_command_socket()
    print("Program terminated")

