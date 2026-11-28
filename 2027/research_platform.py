"""Mission template."""

from pybricks.hubs import PrimeHub
from pybricks.parameters import Stop
from pybricks.tools import StopWatch, multitask, run_task, wait

from pupdevices import PupDevices
from yaw import Yaw

MAX_VOLTAGE = 7000
USE_GYRO = True
DRIVE = (500, (400, 400), 300, (500, 500))   # speed, accel, turn_rate, turn_accel
FAST = (977, 977)
SLOW=(200, 200)
YAW = dict(
    min_velocity=50,
    max_velocity=500,
    acceleration=800,
    stop_action=Stop.BRAKE,
)

YAW_SLOW = dict(
    min_velocity=50,
    max_velocity=300,
    acceleration=500,
    stop_action=Stop.BRAKE,
)


async def delayed(ms, make_coro):
    """Start make_coro() only after ms milliseconds. Pass a lambda, not a call."""
    await wait(ms)
    await make_coro()


async def mission(pd, yaw, yaw_slow):
    db, arm_left = pd.drive_base, pd.action_left
    arm_right = pd.action_right
    watch = StopWatch()

    db.settings(*DRIVE)

    # ---------
    await db.straight(150)
    await yaw(222)
    await db.straight(-610)
    await yaw(-2)
    await wait(100)
    await db.straight(113)
    await arm_right.run_angle(400, 150)
    db.settings(*FAST)
    await db.straight(-70)
    await arm_right.run_angle(1000, -150)
    await db.straight(70)
    db.settings(*DRIVE)
    await yaw(-4)
    await multitask(arm_left.run_angle(3000, 3800), delayed(2750, lambda: yaw(0))) #2800 #3
    # await yaw_slow(-7)
    # await wait(150)
    # await yaw_slow(1)
    # await yaw_slow(-5)
    # # await yaw(0)
    # # await yaw(-5)
    # await yaw(0)
    await yaw(-10)
    db.settings(*SLOW)
    await pd.straight(-120)
    db.settings(*DRIVE)
    await multitask(yaw(228), arm_right.run_angle(500,25))
    await db.straight(800)
    # ---------

    print("Run took " + str(watch.time() / 1000) + " seconds.")


def main():
    hub = PrimeHub()
    print(f"{hub.system.name()}: {hub.battery.voltage()} mV")
    hub.speaker.beep()

    pd = PupDevices()
    pd.left_motor.settings(max_voltage=MAX_VOLTAGE)
    pd.right_motor.settings(max_voltage=MAX_VOLTAGE)

    hub.imu.reset_heading(0)
    pd.drive_base.use_gyro(USE_GYRO)

    yaw = Yaw(hub, pd.right_motor, pd.left_motor, **YAW)
    yaw_slow = Yaw(hub, pd.right_motor, pd.left_motor, **YAW_SLOW)
    try:
        run_task(mission(pd, yaw, yaw_slow))
    finally:
        pd.drive_base.stop()
        #hub.speaker.beep(1000, 100)


if __name__ == "__main__":
    main()
#21.2s
