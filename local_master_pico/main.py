from time import sleep, ticks_ms, ticks_diff
#import network
#from credentials import WIFI_SSID, WIFI_PASSWORD
#import socket
from udp_post import flow, initialize_udp_post, close_udp_post, check_commands, send_command_ack, close_command_socket
from machine import Pin
from water_storage import save_total_pulses, load_total_pulses
from timersmanager import TimersManager

# ****************************  MAIN LOOP  *********************************
led = Pin(22, Pin.OUT)

def led_on():
    led.on()

def led_off():
    led.off()

led_on()        
sleep(2)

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
        payload["total_gallons"] = current_gallons
        payload["total_pulses"]  = total_pulses
        payload["flow_rate"] = flow_rate
        flow(payload, led_state_error_mode)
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
            flow({"flow_detector":"wet"}, led_state_error_mode)
            print("Going to: WET_STATE")

    elif state == WET_STATE:
        if total_pulses == last_drip:
            state = DRY_STATE
            led_set_mode(1)
            flow({"flow_detector":"dry"}, led_state_error_mode)
            print("Going to: DRY_STATE")
        else:
            last_drip = total_pulses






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


print("version 6")
METER_ID = "meter_1"
SESSION_ID = "ss1"
debug_string = "initially no errors"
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
testit = True

last_total_gallons = total_gallons
last_flow_time = ticks_ms()
flow_rate = 0.0
last_flow_rate = 0.0
FLOW_RATE_TOLERANCE = 0.01

post_update_timer = TimersManager()
post_update_timer.Start("post_it",3000) 
post_update_timer.Start("flow_rate",60000)  
post_update_timer.Start("tester",15000)  
post_update_timer.Start("flow_detection",1000) 
post_update_timer.Start("heartbeat", 10000) 




#led = Pin(22, Pin.OUT)
#led = Pin("LED", Pin.OUT)  # on board LED
ON_STATE = 0
OFF_STATE = 1
CYCLE_STATE = 2
#led.on()
led_state = ON_STATE
post_update_timer.Start("led_on", 250) 
post_update_timer.Start("led_off", 250)
post_update_timer.Start("led_cycle", 3000) 
led_mode = 1
cycle_counter = led_mode
def led_messages():
    global led_state, cycle_counter

    if led_state == ON_STATE:
        if post_update_timer.Expired("led_on"):
            led.off()
            post_update_timer.ReStart("led_off")
            led_state = OFF_STATE

    elif led_state == OFF_STATE:
        if post_update_timer.Expired("led_off"):
            cycle_counter -= 1
            if (cycle_counter == 0):
                cycle_counter = led_mode
                post_update_timer.ReStart("led_cycle")
                led_state = CYCLE_STATE
            else:
                led.on()
                post_update_timer.ReStart("led_on")
                led_state = ON_STATE

    else:  # must be cycle state
        if post_update_timer.Expired("led_cycle"):
            led.on()
            post_update_timer.ReStart("led_on")
            led_state = ON_STATE


    return 0

def led_set_mode(mode):
    global led_mode
    led_mode = mode

def led_state_error_mode():
    led.on()

flow({"meter_id":"meter_1", "heartbeat":"1"}, led_state_error_mode)
print("READY!!!!!!!!!!!!!!!")
# ****************************  MAIN LOOP  ********************************* 
try:
    while True:

# -----------------------------------
    # Calculate flow rate every 60 seconds
    # -----------------------------------
        led_messages()
        if post_update_timer.Expired("flow_rate"):
            post_update_timer.ReStart("flow_rate")
            now = ticks_ms()
            total_gallons = convert_to_gallons(total_pulses)
            elapsed_ms = ticks_diff(now, last_flow_time)
            gallons_measured = total_gallons - last_total_gallons
            flow_rate = gallons_measured * 60000 / elapsed_ms
            print("60sec: Elapsed ms=", elapsed_ms, "  Gallons=", gallons_measured, "  GPM=", flow_rate)
            last_total_gallons = total_gallons
            last_flow_time = now
            post_if_changed("60secPost:")

        if post_update_timer.Expired("post_it"):
            post_update_timer.ReStart("post_it")
            save_if_changed()
            post_if_changed("3secPost:")

        if post_update_timer.Expired("flow_detection"):
            post_update_timer.ReStart("flow_detection")
            flow_detection_state_machine()

        if post_update_timer.Expired("heartbeat"):
            post_update_timer.ReStart("heartbeat")
            print("sending heartbeat")
            flow({"meter_id":"meter_1", "heartbeat":"1"}, led_state_error_mode)

        command = check_commands()
        if command is not None:
            print("Command received:", command)
            if command == "RESET_PULSES":
                reset_meter_pulse_count()
                print("Sending: Reset command acknowledged")
                send_command_ack("RESET_OK")



        # if post_update_timer.Expired("tester"):
        #     post_update_timer.ReStart("tester")
        #     total_pulses += 1703/4



except KeyboardInterrupt:
    print("\nCtrl+C received - stopping program")

finally:
    print("Cleaning up resources, turning led off")
    led_off()
    print("Cleaning up resources")
    close_udp_post() 
    close_command_socket()
    print("Program terminated")

