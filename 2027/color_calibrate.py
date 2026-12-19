from pybricks.hubs import PrimeHub
from pybricks.parameters import Button, Color, Direction, Port, Side, Stop
from pybricks.pupdevices import (ColorSensor, ForceSensor, Motor,
                                 UltrasonicSensor)
from pybricks.robotics import DriveBase
from pybricks.tools import StopWatch, run_task, wait

from pupdevices import PupDevices
from yaw import Yaw

hub = PrimeHub()
print(f"{hub.battery.voltage()/1000} Volt")
watch = StopWatch()
hub.speaker.beep()
pd = PupDevices()

"""
Color.RED = Color(h=353, s=96, v=72)
Color.ORANGE = Color(h=11, s=89, v=81)
Color.BLUE = Color(h=216, s=98, v=37)
Color.LIGHTBLUE = Color(h=198, s=92, v=75)
Color.LIGHTGREEN = Color(h=93, s=73, v=53)
Color.WHITE = Color(h=176, s=13, v=93)
Color.YELLOW = Color(h=52, s=79, v=81)
Color.GREY = Color(h=195, s=43, v=45)

"""

while True:
    print(f"Color: {pd.color.color()}, hsv: {pd.color.hsv()}")
    wait(500)