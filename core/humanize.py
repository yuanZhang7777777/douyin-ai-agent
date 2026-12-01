import time
import random


def random_delay(min_sec: float = 1.0, max_sec: float = 5.0):
    delay = random.uniform(min_sec, max_sec)
    time.sleep(delay)


def human_click(device, x: int, y: int, variance: int = 10):
    offset_x = random.randint(-variance, variance)
    offset_y = random.randint(-variance, variance)
    random_delay(0.1, 0.3)
    device.click(x + offset_x, y + offset_y)


def human_swipe(device, start_x: int, start_y: int, end_x: int, end_y: int):
    offset_start_x = random.randint(-5, 5)
    offset_start_y = random.randint(-5, 5)
    offset_end_x = random.randint(-5, 5)
    offset_end_y = random.randint(-5, 5)

    duration = random.uniform(0.3, 0.8)

    device.swipe(
        start_x + offset_start_x,
        start_y + offset_start_y,
        end_x + offset_end_x,
        end_y + offset_end_y,
        duration
    )


def random_scroll_distance(height: int) -> tuple:
    scroll_distance = random.randint(int(height * 0.3), int(height * 0.6))
    direction = random.choice(["up", "down"])

    if direction == "up":
        return (0, -scroll_distance)
    else:
        return (0, scroll_distance)


def should_take_break(probability: float = 0.1) -> bool:
    return random.random() < probability


def random_rest_duration() -> float:
    return random.uniform(5.0, 30.0)
