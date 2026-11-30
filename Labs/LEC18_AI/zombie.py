import math
import random

import py_trees
from pico2d import (
    draw_rectangle,
    get_canvas_height,
    get_canvas_width,
    load_font,
    load_image,
)

import common
import game_framework


# 좀비 이동 속도: km/h → m/s → pixel/s
PIXEL_PER_METER = 10.0 / 0.3
RUN_SPEED_KMPH = 10.0
RUN_SPEED_MPM = RUN_SPEED_KMPH * 1000.0 / 60.0
RUN_SPEED_MPS = RUN_SPEED_MPM / 60.0
RUN_SPEED_PPS = RUN_SPEED_MPS * PIXEL_PER_METER

CHASE_DISTANCE_PX = 7.0 * PIXEL_PER_METER
PATROL_ARRIVAL_DISTANCE = 10.0

TIME_PER_ACTION = 0.5
ACTION_PER_TIME = 1.0 / TIME_PER_ACTION
FRAMES_PER_ACTION = 10

ANIMATION_NAMES = ['Walk', 'Idle']
Status = py_trees.common.Status


class IsBoyNearby(py_trees.behaviour.Behaviour):
    def __init__(self, zombie):
        super().__init__("Is Boy Nearby")
        self.zombie = zombie

    def update(self):
        boy = common.boy
        if boy is None:
            return Status.FAILURE

        distance = math.hypot(
            boy.x - self.zombie.x,
            boy.y - self.zombie.y,
        )

        if distance < CHASE_DISTANCE_PX:
            return Status.SUCCESS

        return Status.FAILURE


class SetPatrolLocation(py_trees.behaviour.Behaviour):
    def __init__(self, zombie):
        super().__init__("Set Patrol Location")
        self.zombie = zombie

    def update(self):
        zombie = self.zombie
        px, py = zombie.patrol_locations[zombie.loc_no]

        # 추적이 끝나도 가던 지점 번호를 유지한다.
        # 그 지점에 도착했을 때만 다음 번호로 넘어간다.
        if math.hypot(px - zombie.x, py - zombie.y) < PATROL_ARRIVAL_DISTANCE:
            zombie.loc_no = (zombie.loc_no + 1) % len(zombie.patrol_locations)

        x, y = zombie.patrol_locations[zombie.loc_no]
        zombie.set_target(x, y)
        return Status.SUCCESS


class MoveToTargetLocation(py_trees.behaviour.Behaviour):
    def __init__(self, name, zombie):
        super().__init__(name)
        self.zombie = zombie

    def update(self):
        zombie = self.zombie
        dx = zombie.tx - zombie.x
        dy = zombie.ty - zombie.y
        distance = math.hypot(dx, dy)
        step = RUN_SPEED_PPS * game_framework.frame_time

        # 한 프레임 안에 도착하면 목표를 지나치지 않도록 좌표를 맞춘다.
        if distance <= step:
            zombie.x, zombie.y = zombie.tx, zombie.ty
            zombie.speed = 0.0
            zombie.state = 'Idle'
            return Status.SUCCESS

        zombie.dir = math.atan2(dy, dx)
        zombie.speed = RUN_SPEED_PPS
        zombie.state = 'Walk'
        zombie.x += dx / distance * step
        zombie.y += dy / distance * step
        return Status.RUNNING


class MoveToBoy(MoveToTargetLocation):
    def __init__(self, zombie):
        super().__init__("Move To Boy", zombie)

    def update(self):
        # 소년의 위치는 움직이므로 추적 중에는 매 프레임 갱신한다.
        boy = common.boy
        self.zombie.set_target(boy.x, boy.y)
        return super().update()

    def terminate(self, new_status):
        if new_status == Status.INVALID:
            self.zombie.state = 'Idle'
            self.zombie.speed = 0.0
            self.zombie.blackboard.unset('target')


class Zombie:
    images = None
    font = None
    marker_image = None

    def load_images(self):
        if Zombie.images is None:
            Zombie.images = {
                name: [
                    load_image(f'./zombie/{name} ({i}).png')
                    for i in range(1, 11)
                ]
                for name in ANIMATION_NAMES
            }
            Zombie.font = load_font('ENCR10B.TTF', 40)
            Zombie.marker_image = load_image('hand_arrow.png')

    def __init__(self, x=None, y=None):
        self.load_images()

        self.x = x if x is not None else random.randint(100, get_canvas_width() - 100)
        self.y = y if y is not None else random.randint(100, get_canvas_height() - 100)
        self.dir = 0.0
        self.speed = 0.0
        self.frame = random.randint(0, 9)
        self.state = 'Idle'
        self.ball_count = 0

        self.tx, self.ty = None, None
        self.patrol_locations = [
            (43, 274),
            (1118, 274),
            (1050, 494),
            (575, 804),
            (235, 991),
            (575, 804),
            (1050, 494),
            (1118, 274),
        ]
        self.loc_no = 0

        self.blackboard = py_trees.blackboard.Client(
            name="Zombie",
            namespace="/",
        )
        self.blackboard.register_key(
            key="target",
            access=py_trees.common.Access.WRITE,
        )

        self.build_chase_or_patrol_tree()

    def set_target(self, x, y):
        self.tx, self.ty = x, y
        self.blackboard.target = (int(x), int(y))

    def build_chase_or_patrol_tree(self):
        # 추적 중에도 소년이 7m 안에 있는지 매 프레임 검사한다.
        chase = py_trees.composites.Sequence(
            name="Chase",
            memory=False,
            children=[
                IsBoyNearby(self),
                MoveToBoy(self),
            ],
        )

        # 순찰 중에는 현재 지점에 도착할 때까지 이동 노드를 이어간다.
        patrol = py_trees.composites.Sequence(
            name="Patrol",
            memory=True,
            children=[
                SetPatrolLocation(self),
                MoveToTargetLocation("Move To", self),
            ],
        )

        # 순찰 중에도 매 프레임 우선순위가 높은 Chase부터 확인한다.
        root = py_trees.composites.Selector(
            name="Chase or Patrol",
            memory=False,
            children=[chase, patrol],
        )

        self.tree = py_trees.trees.BehaviourTree(root)

    def update(self):
        dt = game_framework.frame_time
        self.frame = (
            self.frame + FRAMES_PER_ACTION * ACTION_PER_TIME * dt
        ) % FRAMES_PER_ACTION

        self.tree.tick()

    def draw(self):
        image = Zombie.images[self.state][int(self.frame)]

        if math.cos(self.dir) < 0:
            image.composite_draw(0, 'h', self.x, self.y, 100, 100)
        else:
            image.draw(self.x, self.y, 100, 100)

        Zombie.font.draw(
            self.x - 10, self.y + 60,
            f'{self.ball_count}', (0, 0, 255),
        )

        if self.blackboard.exists('target'):
            target_x, target_y = self.blackboard.target
            Zombie.marker_image.draw(target_x + 17, target_y - 25)

        draw_rectangle(*self.get_bb())

    def get_bb(self):
        return self.x - 50, self.y - 50, self.x + 50, self.y + 50

    def handle_collision(self, group, other):
        if group == 'zombie:ball':
            self.ball_count += 1