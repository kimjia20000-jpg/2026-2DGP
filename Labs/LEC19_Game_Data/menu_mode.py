import pickle
import tomllib
from pathlib import Path

from pico2d import *
import game_framework
import game_world
import common
import play_mode

from ground import Ground
from boy import Boy
from ball import Ball
from zombie import Zombie

menu = None
menu_font = None
load_message = ""


def init():
    global menu, menu_font, load_message
    menu = load_image('menu.png')
    menu_font = load_font('ENCR10B.TTF', 24)
    load_message = ''


def finish():
    global menu
    menu = None


def pause():
    pass


def resume():
    pass


# [N] 새 게임: 게임 월드를 새로 만든다.
def create_new_world():
    data_path = Path(__file__).with_name('zombie_data.toml')
    with data_path.open('rb') as file:
        zombies = [Zombie(**data) for data in tomllib.load(file)["zombies"]]

    enter_world(Boy(), zombies, [Ball() for _ in range(30)])


def enter_world(boy, zombies, balls):
    ground = Ground()
    game_world.clear()
    game_world.add_object(ground, 0)
    game_world.add_objects(balls)
    common.boy = boy
    game_world.add_object(common.boy)
    game_world.add_collision_pair('boy:ball', common.boy, None)

    game_world.add_objects(zombies, 1)
    for zombie in zombies:
        game_world.add_collision_pair('zombie:ball', zombie, None)

    for ball in balls:
        game_world.add_collision_pair('boy:ball', None, ball)
        game_world.add_collision_pair('zombie:ball', None, ball)


class SaveReader(pickle.Unpickler):
    def find_class(self, module, name):
        raise pickle.UnpicklingError("Expected plain game data")


def load_saved_world():
    global load_message
    try:
        with play_mode.SAVE_PATH.open('rb') as file:
            data = SaveReader(file).load()
        if not isinstance(data, dict) or data.get('version') != 1:
            raise ValueError("Unsupported save format")

        saved = data['boy']
        boy = Boy()
        boy.x, boy.y = saved['x'], saved['y']
        boy.face_dir = saved['face_dir']
        boy.ball_count = saved['ball_count']
        # 재시작 전 누르고 있던 방향키는 해제된 상태로 시작한다.
        boy.frame = saved['frame'] if saved['state'] == 'IDLE' else 0

        balls = [Ball(item['x'], item['y']) for item in data['balls']]
        zombies = []
        for item in data['zombies']:
            zombie = Zombie(item['name'], item['x'], item['y'], item['size'], item['loc_no'])
            zombie.tx, zombie.ty = item['tx'], item['ty']
            zombie.dir, zombie.frame = item['dir'], item['frame']
            zombie.state = item['state']
            zombie.ball_count = item['ball_count']
            zombie.blackboard.target = item['target']
            zombies.append(zombie)
    except FileNotFoundError:
        load_message = 'No saved game. Press N for a new game.'
        return False
    except (OSError, pickle.UnpicklingError, EOFError, ValueError, KeyError, TypeError) as error:
        load_message = 'Could not load savegame.pkl'
        print(load_message, error)
        return False

    enter_world(boy, zombies, balls)
    return True


def handle_events():
    for event in get_events():
        if event.type == SDL_QUIT:
            game_framework.quit()
        elif event.type == SDL_KEYDOWN and event.key == SDLK_ESCAPE:
            game_framework.quit()
        elif event.type == SDL_KEYDOWN and event.key == SDLK_l:
            if load_saved_world():
                game_framework.change_mode(play_mode)
            return
        elif event.type == SDL_KEYDOWN and event.key == SDLK_n:
            print('Create New World!')
            create_new_world()
            game_framework.change_mode(play_mode)
            return  # 모드를 바꿨으므로 남은 이벤트는 처리하지 않는다.


def update():
    pass


def render():
    clear_canvas()
    menu.draw(get_canvas_width() // 2, get_canvas_height() // 2)
    if load_message:
        menu_font.draw(22, 58, load_message, (0, 0, 0))
        menu_font.draw(20, 60, load_message, (255, 255, 255))
    update_canvas()
