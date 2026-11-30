import pickle
from pathlib import Path
from tempfile import NamedTemporaryFile
from time import monotonic

from pico2d import *
from ball import Ball
from zombie import Zombie
import game_world
import game_framework
import common


SAVE_PATH = Path(__file__).with_name("savegame.pkl")
message = ""
message_until = 0.0
message_font = None


def save_game():
    global message, message_until
    data = {
        "version": 1,
        "boy": common.boy.__getstate__(),
        "zombies": [],
        "balls": [],
    }
    for layer in game_world.world:
        for obj in layer:
            if isinstance(obj, Zombie):
                data["zombies"].append(obj.__getstate__())
            elif isinstance(obj, Ball):
                data["balls"].append(obj.__getstate__())

    # 쓰기가 끝난 파일만 기존 저장 파일과 교체한다.
    temporary = None
    try:
        with NamedTemporaryFile(dir=SAVE_PATH.parent, delete=False) as file:
            temporary = Path(file.name)
            pickle.dump(data, file, protocol=pickle.HIGHEST_PROTOCOL)
        temporary.replace(SAVE_PATH)
        message = "GAME SAVED"
    except OSError as error:
        message = "SAVE FAILED"
        print(error)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    message_until = monotonic() + 2.0


def handle_events():
    event_list = get_events()
    for event in event_list:
        if event.type == SDL_QUIT:
            game_framework.quit()
            return
        elif event.type == SDL_KEYDOWN and event.key == SDLK_ESCAPE:
            game_framework.quit()
        elif event.type == SDL_KEYDOWN and event.key == SDLK_s:
            save_game()
        else:
            common.boy.handle_event(event)


def init():
    global message_font, message
    message_font = load_font("ENCR10B.TTF", 32)
    message = ""


def pause():
    common.boy.pause()


def resume():
    pass


def finish():
    game_world.clear()
    common.boy = None


def update():
    game_world.update()
    game_world.handle_collisions()  # 모든 객체를 움직인 다음 충돌을 검사한다.


def render():
    clear_canvas()
    game_world.render()
    if message and monotonic() < message_until:
        x, y = 24, get_canvas_height() - 40
        message_font.draw(x + 2, y - 2, message, (0, 0, 0))
        message_font.draw(x, y, message, (255, 255, 255))
    update_canvas()
