from pico2d import get_canvas_height, load_font, load_image


class BlackboardView:
    def __init__(self, blackboard):
        self.blackboard = blackboard
        self.image = load_image('blackboard.png')
        self.font = load_font('ENCR10B.TTF', 20)

    def update(self):
        pass

    def draw(self):
        left = 12
        top = get_canvas_height() - 12

        self.image.draw(
            left + self.image.w // 2,
            top - self.image.h // 2,
        )

        self.font.draw(left + 24, top - 35, 'BLACKBOARD', (255, 255, 255))

        if self.blackboard.exists('target'):
            text = f'/target: {self.blackboard.target}'
        else:
            text = '/target: waiting'

        self.font.draw(left + 24, top - 72, text, (255, 255, 255))