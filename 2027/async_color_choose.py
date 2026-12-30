from pybricks.hubs import PrimeHub
from pybricks.parameters import Button, Color
from pybricks.tools import Matrix, StopWatch, run_task, multitask, wait
from pybricks.pupdevices import Motor

from pupdevices import PupDevices
from yaw import Yaw

CompetitionMode = False

# ========================================
# MODULE IMPORTS
# ========================================

# Format:
# try: import (file)
# except ImportError: (file) = None

try: import across
except ImportError: across = None

try: import drone_survey
except ImportError: drone_survey = None

try: import forest_elder
except ImportError: forest_elder = None

try: import keystone_species
except ImportError: keystone_species = None

try: import lucky_leaves
except ImportError: lucky_leaves = None

try: import rare_seeds
except ImportError: rare_seeds = None

try: import research_platform
except ImportError: research_platform = None

try: import rock
except ImportError: rock = None

try: import seeds_of_renewal
except ImportError: seeds_of_renewal = None

# ========================================
# COLOR ASIGNMENT
# ========================================

Color.RED = Color(h=353, s=96, v=72)
Color.ORANGE = Color(h=11, s=89, v=81)
Color.BLUE = Color(h=216, s=98, v=37)
Color.LIGHTGREEN = Color(h=93, s=73, v=53)
Color.LIGHTBLUE = Color(h=198, s=92, v=75)
Color.WHITE = Color(h=176, s=13, v=93)
Color.YELLOW = Color(h=52, s=79, v=81)
Color.GREY = Color(h=195, s=43, v=45)
Color.MAGENTA = Color(h=344, s=96, v=32)

mission_colors = [
    Color.RED,
    Color.ORANGE,
    Color.MAGENTA,
    Color.LIGHTGREEN,
    Color.LIGHTBLUE,
    Color.WHITE,
    Color.YELLOW,
    Color.GREY,
    Color.NONE
]

# Format: Farbe: (Modul, Countdown-Sekunden, Name, Start-Kurs)
# Start-Kurs = Wert aus reset_heading() in main() der jeweiligen Fahrt
MISSIONS = {
    Color.LIGHTBLUE: (across, 3, "Across", 0),
    Color.ORANGE: (drone_survey, 3, "Drone Survey", 90),
    Color.GREY: (forest_elder, 3, "Forest Elder", 0),
    Color.WHITE: (keystone_species, 3, "Keystone Species", 0),
    Color.MAGENTA: (lucky_leaves, 3, "Lucky Leaves", 0),
    Color.LIGHTGREEN: (research_platform, 3, "Research Platform", 0),
    Color.RED: (rock, 3, "Rock", 0),
    Color.YELLOW: (seeds_of_renewal, 3, "Seeds of Renewal", 0),
}

# Folgefahrten am gleichen Aufsatz: starten automatisch nach der ersten Fahrt
# Format: Farbe: (Modul, Countdown-Sekunden, Name, Start-Kurs)
FOLLOW_UPS = {
    Color.RED: (rare_seeds, 5, "Rare Seeds", 0),
}

# Wie lange (ms) die Farbe während der Fahrt fehlen darf, bevor abgebrochen wird
# Standard: 200 ms. Länger für Aufsätze, die sich beim Fahren etwas abheben.
HALT_TOLERANCE = {
    Color.LIGHTGREEN: 1500,  # Research Platform: Aufsatz hebt sich manchmal kurz
}

# Nach welcher Fahrt die Gesamtzeit am Display erscheint
# None = sobald alle verfügbaren Fahrten mindestens einmal gefahren sind
# oder Name der letzten Fahrt, z.B. "Across"
LAST_MISSION = "Seeds of Renewal"

# ========================================
# HARDWARE INITIALISATION
# ========================================

hub = PrimeHub()
pd = PupDevices()
timer = StopWatch()
competition_timer = StopWatch()
competition_timer.pause()
competition_timer.reset()

competition_seconds = 150

# Gesamtzeit fürs Display, läuft in beiden Modi (ohne 150-s-Abbruch)
total_timer = StopWatch()
total_timer.pause()
total_timer.reset()
driven = set()  # Namen der schon gefahrenen Fahrten

print(f"\n{'='*40}")
print(f"System: {hub.system.name()}")
print(f"Batterie: {hub.battery.voltage()} mV")
print(f"Strom: {hub.battery.current()} mA")
print(f"{'='*40}\n")

if hub.battery.voltage() < 7500:
    print("⚠️  WARNUNG: Batterie niedrig!")
    for _ in range(3):
        hub.speaker.beep(200, 100)
        wait(100)

colors = list(pd.color.detectable_colors())
colors.extend(mission_colors)
pd.color.detectable_colors(colors)

# ========================================
# HELPER FUNCTIONS
# ========================================

# Unter dieser Helligkeit (v) gilt immer: nichts drauf.
# Sonst erkennt Pybricks den leeren Sensor manchmal als dunkles Blau (Lucky Leaves).
NONE_MAX_V = 10

def read_color():
    if pd.color.hsv().v < NONE_MAX_V: return Color.NONE
    return pd.color.color()

async def read_color_async():
    if (await pd.color.hsv()).v < NONE_MAX_V: return Color.NONE
    return await pd.color.color()

async def check_color(sensor_color, pd):
    color = await read_color_async()
    return sensor_color is None or color == sensor_color

async def is_module_mounted(module_color, pd, tolerance=200):
    if module_color is None: return False
    color = await read_color_async()
    if color != module_color:
        for i in range(tolerance // 10):
            check = await check_color(module_color, pd)
            if check: return True
            await wait(10)
        return False
    return True

async def module_halt(module_color, pd, tolerance=200):
    check = await is_module_mounted(module_color, pd, tolerance)
    while check:
        await wait(200)
        check = await is_module_mounted(module_color, pd, tolerance)
    return False

async def play_countdown(seconds: int):
    timer.reset()
    timer.resume()
    if seconds <= 0: return

    buffer = max(0, seconds - 3) * 1000
    if timer.time() < buffer: await wait(buffer - timer.time())

    for _ in range(3):
        await hub.speaker.beep(370, 250)
        await wait(500)

    await hub.speaker.beep(740, 500)
    await wait(250)

async def play_mission_identified():
    for _ in range(3):
        await hub.speaker.beep(523, 100)
        await wait(100)

async def play_mission_success():
    await hub.speaker.beep(523, 100)
    await hub.speaker.beep(370, 500)

async def await_buttons_pressed(*buttons):
    while not any([ button in hub.buttons.pressed() for button in buttons ]): await wait(20)
    return True

async def await_competition_time():
    while competition_timer.time() < competition_seconds * 1000: await wait(20)
    raise SystemExit

async def await_color_change(pd, active_color):
    while ( await read_color_async() ) == active_color:
        await wait(100)

async def play_starting_sounds(seconds: int):
    if seconds <= 0: return
    else: 
        await play_mission_identified()
        result = await multitask(play_countdown(seconds), await_buttons_pressed(Button.LEFT), await_competition_time(), race=True)
        return result[1]  # True wenn LEFT gedrückt

def stop_all_motors():
    try: pd.drive_base.stop()
    except: pass
    for attr in dir(pd):
        try: 
            if isinstance(getattr(pd, attr), Motor): getattr(pd, attr).stop()
        except: pass

def prepare_mission(mission, heading):
    # Macht das gleiche wie main() in den einzelnen Fahrten
    pd.left_motor.settings(max_voltage=mission.MAX_VOLTAGE)
    pd.right_motor.settings(max_voltage=mission.MAX_VOLTAGE)
    hub.imu.reset_heading(heading)
    pd.drive_base.use_gyro(mission.USE_GYRO)
    args = [pd, Yaw(hub, pd.right_motor, pd.left_motor, **mission.YAW)]
    if hasattr(mission, "YAW_SLOW"):
        args.append(Yaw(hub, pd.right_motor, pd.left_motor, **mission.YAW_SLOW))
    return args

# Ziffern 0-9 fürs Display (5 Zeilen mit je 5 Pixeln)
DIGITS = [
    "01110 01010 01010 01010 01110",
    "00100 01100 00100 00100 01110",
    "01110 00010 01110 01000 01110",
    "01110 00010 01110 00010 01110",
    "01010 01010 01110 00010 00010",
    "01110 01000 01110 00010 01110",
    "01110 01000 01110 01010 01110",
    "01110 00010 00100 00100 00100",
    "01110 01010 01110 01010 01110",
    "01110 01010 01110 00010 01110",
]

def is_last_mission(name):
    if LAST_MISSION is not None: return name == LAST_MISSION
    for missions in (MISSIONS, FOLLOW_UPS):
        for mission, countdown, other, heading in missions.values():
            if mission is not None and other not in driven: return False
    return True

def show_total_time():
    # Zeigt die Gesamtzeit in Sekunden, Ziffer für Ziffer, in Dauerschleife.
    # Läuft im Hintergrund weiter, bis die nächste Fahrt startet.
    total = total_timer.time()
    print(f"Gesamtzeit: {total / 1000:.1f}s")
    blank = Matrix([[0] * 5 for _ in range(5)])
    frames = []
    for digit in str(total // 1000):
        image = Matrix([[int(pixel) * 100 for pixel in row] for row in DIGITS[int(digit)].split()])
        frames += [image, image, image, blank]
    frames += [blank, blank, blank]  # Pause vor der Wiederholung
    hub.display.animate(frames, 250)

def print_available_missions():
    print("Verfügbare Missionen:")
    print(f"{'='*40}")
    for color, (func, countdown, name, heading) in MISSIONS.items():
        status = "✓" if func is not None else "✗"
        print(f"  {status} {name:15s} - {color}")
        if color in FOLLOW_UPS:
            func, countdown, name, heading = FOLLOW_UPS[color]
            status = "✓" if func is not None else "✗"
            print(f"    {status} danach {name} (nach {countdown}s, LEFT im Countdown = direkt {name})")
    print(f"{'='*40}\n")
    print("RIGHT Button: Modus wechseln")
    print("LEFT Button: Countdown abbrechen\n")
    hub.speaker.beep()


# ========================================
# MISSION STARTEN
# ========================================
async def run_mission(sensor_color, custom_countdown=None, follow_up=False):

    # Identify mission and countdown duration
    missions = FOLLOW_UPS if follow_up else MISSIONS
    if sensor_color not in missions: return False
    mission, default_countdown, name, heading = missions[sensor_color]
    if mission is None:
        print(f"❌ {name} nicht verfügbar!")
        await hub.speaker.beep(200, 500)
        await wait(1000)
        return False
    else: 
        countdown = custom_countdown if custom_countdown is not None else default_countdown
        print(f"\n{'='*40}")
        print(f"Mission: {name}")
        print(f"Farbe: {sensor_color}")
        print(f"Countdown: {countdown}s")
        print(f"{'='*40}\n")
    
    # Run countdown
    result = await multitask(play_starting_sounds(countdown), module_halt(sensor_color, pd), await_competition_time(), race=True)
    if False in result: 
        print("Countdown abgebrochen")
        hub.light.on(Color.ORANGE)
        await play_mission_success()
        await wait(500)
        return False

    # LEFT im Countdown: erste Fahrt überspringen, direkt Folgefahrt (z.B. nach Fehler bei Rock)
    if result[0] and not follow_up and sensor_color in FOLLOW_UPS:
        print(f"{name} übersprungen")
        return await run_mission(sensor_color, custom_countdown=0, follow_up=True)

    mission_timer = StopWatch()
    finished = False
    try:

        # Run mission
        print(f"Starte {name}...")
        hub.display.off()
        total_timer.resume()  # startet bei der ersten Fahrt, danach ohne Wirkung
        args = prepare_mission(mission, heading)
        tolerance = HALT_TOLERANCE.get(sensor_color, 200)
        result = await multitask(mission.mission(*args), module_halt(sensor_color, pd, tolerance), await_competition_time(), race=True)
        
        # Result
        if result[1] == False:
            print(f"ABBRUCH: Farbe verloren!")
            await hub.speaker.beep(200, 300)
        else: finished = True

        elapsed = mission_timer.time() / 1000
        print(f"\n✅ {name} fertig in {elapsed:.1f}s")

    except Exception as e:
        print(f"\n❌ FEHLER in {name}: {e}")
        await hub.speaker.beep(200, 1000)
        await wait(1000)

    finally:
        stop_all_motors()

    driven.add(name)
    if is_last_mission(name): show_total_time()
    await play_mission_success()
    hub.light.on(Color(h=0, s=100, v=100))

    # Folgefahrt am gleichen Aufsatz (z.B. Rock -> Rare Seeds)
    if finished and not follow_up and sensor_color in FOLLOW_UPS:
        return await run_mission(sensor_color, follow_up=True)
    return True

# ========================================
# HAUPTSCHLEIFE
# ========================================
def main_loop():
    comp_timer_active = False
    waiting = not CompetitionMode
    active_color = Color.NONE
    mission_active = False
    print_available_missions()

    while True:
        hub.light.on(Color(h=0, s=100, v=100))
        
        if Button.RIGHT in hub.buttons.pressed():
            waiting = not waiting
            hub.speaker.beep(400 if waiting else 600, 100)

        color = read_color()
        if color != active_color:
            print("Farbwechsel:", color, pd.color.hsv())   # Debug
            mission_active = False
            timer.reset()
            active_color = color
        
        elif waiting and (mission_active or timer.time() < 1000): 
            wait(100)

        elif not waiting:
            hub.light.on(Color(h=120, s=100, v=100))
            wait(500)
            run_task(await_buttons_pressed(Button.LEFT, Button.RIGHT))
            if Button.LEFT in hub.buttons.pressed():
                competition_timer.resume()
                driven.clear()
                total_timer.reset()
                total_timer.resume()
                active_color = read_color()
                print(f"Wettbewerbs-Timer gestartet: {competition_seconds} Sekunden")
                run_task(run_mission(active_color, custom_countdown=0))
                run_task(await_color_change(pd, active_color))
            waiting = True
            hub.light.on(Color(h=0, s=100, v=100))
            hub.speaker.beep(400 if waiting else 600, 100)
            wait(500)

        elif active_color != Color.NONE and active_color in MISSIONS:
            mission_active = True
            run_task(run_mission(active_color))
            run_task(await_color_change(pd, active_color))
            mission_active = False

        else: wait(100)

# ========================================
# PROGRAMMSTART
# ========================================
if __name__ == "__main__":
    try:
        main_loop()
    except KeyboardInterrupt:
        print("\nProgramm beendet")
    except SystemExit: 
        stop_all_motors()
        run_task(play_mission_success())
    except Exception as e:
        print(f"\nFEHLER: {e}")
        hub.speaker.beep(200, 2000)
        stop_all_motors()
        raise e
    finally:
        stop_all_motors()
