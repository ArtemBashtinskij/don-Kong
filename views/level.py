from __future__ import annotations
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from level import Beam, Ladder

import math
import random
import pygame
from settings import HEIGHT, WIDTH
from assets import font
from checkpoint_cat import draw_cat
BEAM_THICKNESS = 12
SKY_TOP = (8, 13, 36)
SKY_BOTTOM = (55, 37, 64)
MOON_COLOR = (240, 210, 145)
BEAM_FILL = (105, 46, 48)
BEAM_INNER = (72, 31, 38)
BEAM_TOP = (239, 186, 96)
BEAM_RIVET = (247, 214, 135)
LADDER_COLOR = (207, 157, 78)
LADDER_DARK = (112, 76, 39)
GOAL_GOLD = (255, 205, 84)
GOAL_LIGHT = (255, 240, 174)
CHECKPOINT_ACTIVE = (125, 220, 157)
CHECKPOINT_IDLE = (133, 119, 94)


class LevelView:
    def _make_background(self) -> pygame.Surface:
        surface = pygame.Surface((WIDTH, self.world_height)).convert()
        for y in range(self.world_height):
            ratio = y / max(1, self.world_height - 1)
            color = (
                int(SKY_TOP[0] + (SKY_BOTTOM[0] - SKY_TOP[0]) * ratio),
                int(SKY_TOP[1] + (SKY_BOTTOM[1] - SKY_TOP[1]) * ratio),
                int(SKY_TOP[2] + (SKY_BOTTOM[2] - SKY_TOP[2]) * ratio),
            )
            pygame.draw.line(surface, color, (0, y), (WIDTH, y))

        glow = pygame.Surface((280, 280), pygame.SRCALPHA)
        for radius in range(135, 25, -7):
            alpha = max(0, int(4 + (135 - radius) * 0.10))
            pygame.draw.circle(glow, (*MOON_COLOR, alpha), (140, 140), radius)
        surface.blit(glow, (620 - 140, 108 - 140))
        pygame.draw.circle(surface, MOON_COLOR, (620, 108), 47)
        pygame.draw.circle(surface, (221, 187, 123), (605, 95), 9)
        pygame.draw.circle(surface, (231, 201, 142), (636, 122), 5)

        rng = random.Random(24)
        for _ in range(260):
            x = rng.randrange(15, WIDTH - 15)
            y = rng.randrange(20, int(self.world_height * 0.42))
            brightness = rng.randint(70, 190)
            radius = 1 if rng.random() < 0.86 else 2
            pygame.draw.circle(
                surface, (brightness, brightness, brightness), (x, y), radius
            )

        # Дальний силуэт города на нижних этажах.
        rng = random.Random(81)
        for x in range(-10, WIDTH, 48):
            roof = self.ground_y - rng.randrange(245, 465)
            surface.fill("#161d39", (x, roof, 47, self.ground_y-roof))
            surface.fill("#161d39", (x+7, roof-11, 30, 12))
            if rng.random() < 0.5:
                surface.fill("#161d39", (x+16, roof-56, 2, 47))
                surface.fill("#d26968", (x+15, roof-56, 4, 3))
            for y in range(roof+10, self.ground_y, 14):
                for col in range(x+6, x+43, 9):
                    if rng.random() < 0.32:
                        surface.fill("#394368", (col, y, 4, 6))
        rng = random.Random(40)
        x = -25
        base_y = self.ground_y - 8
        while x < WIDTH + 30:
            width = rng.randint(38, 88)
            height = rng.randint(90, 300)
            rect = pygame.Rect(x, base_y - height, width, height)
            pygame.draw.rect(surface, (12, 17, 27), rect)
            pygame.draw.rect(surface, (28, 35, 48), rect, 1)
            for wy in range(rect.top + 14, rect.bottom - 10, 21):
                for wx in range(rect.left + 9, rect.right - 6, 17):
                    if rng.random() < 0.3:
                        pygame.draw.rect(
                            surface, (161, 127, 69), (wx, wy, 3, 5)
                        )
            x += width + rng.randint(5, 19)

        for side_x in (17, WIDTH - 21):
            pygame.draw.line(
                surface, (46, 39, 43), (side_x, 0), (side_x, self.ground_y), 5
            )
            pygame.draw.line(
                surface, (86, 63, 49),
                (side_x + 2, 0), (side_x + 2, self.ground_y), 1,
            )
        for y in range(30, self.ground_y, self.spacing):
            pygame.draw.line(
                surface, (37, 31, 41), (0, y - 24), (WIDTH, y - 24), 1
            )
            for side_x in (17, WIDTH - 21):
                pygame.draw.circle(surface, (70, 52, 39), (side_x, y - 24), 4)
                pygame.draw.circle(surface, (225, 178, 92), (side_x, y - 24), 2)
            altitude = self.altitude(y)
            if int(altitude) % 10 == 0:
                label = font(13, True).render(
                    f"{int(altitude)} м", True, (87, 75, 65)
                )
                surface.blit(label, (WIDTH - label.get_width() - 30, y - 47))

        for index, beam in enumerate(self.beams[1:-1], start=1):
            if index % 3:
                continue
            for x in range(round(beam.x1) + 24, round(beam.x2) - 10, 64):
                pygame.draw.line(
                    surface, (48, 40, 42),
                    (x, round(beam.y) + 12),
                    (x + 18, round(beam.y) + 29), 2,
                )
                pygame.draw.line(
                    surface, (31, 28, 34),
                    (x + 18, round(beam.y) + 29),
                    (x + 18, round(beam.y) + 52), 1,
                )

        rays = pygame.Surface((WIDTH, self.world_height), pygame.SRCALPHA)
        for index in range(0, self.world_height, 520):
            direction = 1 if (index // 520) % 2 == 0 else -1
            start_x = 80 if direction > 0 else WIDTH - 80
            end_x = start_x + direction * 520
            pygame.draw.polygon(
                rays, (234, 190, 105, 8), [
                    (start_x, index + 70),
                    (end_x, index + 260),
                    (end_x, index + 360),
                    (start_x, index + 160),
                ],
            )
        surface.blit(rays, (0, 0))

        vignette = pygame.Surface((WIDTH, self.world_height), pygame.SRCALPHA)
        for index in range(84):
            alpha = int(max(0, (84 - index) * 0.9))
            pygame.draw.rect(
                vignette, (0, 0, 0, alpha),
                (index, 0, WIDTH - index * 2, self.world_height), width=1,
            )
        surface.blit(vignette, (0, 0))
        return surface

    def _make_stars(self) -> list[tuple[int, int, float]]:
        rng = random.Random(109)
        return [
            (
                rng.randrange(30, WIDTH - 30),
                rng.randrange(25, int(self.world_height * 0.5)),
                rng.random() * 6.28,
            )
            for _ in range(60)
        ]

    def draw(
        self,
        surface: pygame.Surface,
        time: float,
        camera_y: float,
        active_checkpoint: int | None = None,
    ) -> None:
        camera = round(camera_y)
        surface.blit(self._background, (0, -camera))

        for x, world_y, phase in self._stars:
            screen_y = world_y - camera
            if -2 <= screen_y <= HEIGHT + 2:
                flicker = 0.4 + 0.6 * (0.5 + 0.5 * math.sin(time * 2.1 + phase))
                color = (int(185 * flicker), int(200 * flicker), int(215 * flicker))
                surface.fill(color, (x, screen_y, 2, 2))

        screen_range = (camera - 60, camera + HEIGHT + 60)
        active_checkpoint = (
            self.active_checkpoint_index
            if active_checkpoint is None
            else active_checkpoint
        )

        for beam in self.beams:
            if screen_range[0] <= beam.y <= screen_range[1]:
                self._draw_beam(surface, beam, camera)

        for ladder in self.ladders:
            if screen_range[0] <= ladder.bottom and ladder.top <= screen_range[1]:
                self._draw_ladder(surface, ladder, camera)

        for checkpoint in self.checkpoints.values():
            if screen_range[0] <= checkpoint.y <= screen_range[1]:
                self._draw_checkpoint(
                    surface, checkpoint, camera,
                    checkpoint.index >= active_checkpoint,
                )

                if checkpoint.index == active_checkpoint:
                    offset = 32 if checkpoint.x < WIDTH / 2 else -32
                    foot_x = round(checkpoint.x + offset)
                    foot_y = round(self.beams[checkpoint.index].y_at(foot_x))
                    draw_cat(surface, foot_x, foot_y - camera, time)

        self._draw_goal(surface, time, camera)
        self._draw_static_hazards(surface, time, camera)
        self._draw_warning_markings(surface, camera)

    def _draw_static_hazards(self, surface, time, camera):
        for puddle in self.puddles:
            puddle.draw(surface, camera, time)
        for spikes in self.spikes:
            spikes.draw(surface, camera, time)
        for vent in self.flame_vents:
            vent.draw(surface, camera, time)
        for ball in self.chain_balls:
            ball.draw(surface, camera, time)

    def _draw_warning_markings(self, surface, camera):
        for spikes in self.spikes:
            y = spikes.y - camera
            if -20 <= y <= 620:
                pygame.draw.line(
                    surface, (170, 55, 45),
                    (round(spikes.x - spikes.width / 2 - 8), round(y)),
                    (round(spikes.x + spikes.width / 2 + 8), round(y)), 1,
                )

    def _draw_beam(self, surface, beam: Beam, camera: float) -> None:
        x1 = round(beam.x1)
        x2 = round(beam.x2)
        y1 = round(beam.y_left - camera)
        y2 = round(beam.y_right - camera)
        t = BEAM_THICKNESS

        pygame.draw.polygon(surface, (12, 17, 26), [
            (x1 + 3, y1 + 5), (x2 + 3, y2 + 5),
            (x2 + 3, y2 + t + 5), (x1 + 3, y1 + t + 5),
        ])
        pygame.draw.polygon(surface, BEAM_FILL, [
            (x1, y1), (x2, y2), (x2, y2 + t), (x1, y1 + t),
        ])
        pygame.draw.polygon(surface, BEAM_INNER, [
            (x1 + 3, y1 + t // 2), (x2 - 3, y2 + t // 2),
            (x2 - 3, y2 + t // 2 + 4), (x1 + 3, y1 + t // 2 + 4),
        ])
        pygame.draw.line(surface, BEAM_TOP, (x1, y1), (x2, y2), 3)
        pygame.draw.aaline(surface, (255, 227, 155), (x1, y1-1), (x2, y2-1))
        pygame.draw.line(
            surface, (153, 80, 66), (x1, y1 + t - 1), (x2, y2 + t - 1), 1
        )
        count = max(1, (x2 - x1) // 38)
        for i in range(1, count):
            ratio = i / count
            rx = x1 + (x2 - x1) * ratio
            ry = y1 + (y2 - y1) * ratio + t // 2 - 1
            pygame.draw.circle(surface, BEAM_RIVET, (round(rx), round(ry)), 2)
        pygame.draw.line(surface, (39, 22, 27), (x1, y1), (x1, y1 + t), 2)
        pygame.draw.line(surface, (39, 22, 27), (x2 - 1, y2), (x2 - 1, y2 + t), 2)

        if not beam.is_ground and beam.hat_direction:
            edge_x = x2 - 16 if beam.hat_direction > 0 else x1 + 16
            edge_y = y2 if beam.hat_direction > 0 else y1
            direction = beam.hat_direction
            for index in range(2):
                ex = edge_x + direction * index * 9
                pygame.draw.polygon(surface, (225, 164, 81), [
                    (ex - 4, edge_y + t + 3),
                    (ex + 4, edge_y + t + 3),
                    (ex, edge_y + t + 8),
                ])

    def _draw_ladder(self, surface, ladder: Ladder, camera: float) -> None:
        top = round(ladder.top - camera)
        bottom = round(ladder.bottom - camera)
        left = round(ladder.x - 9)
        right = round(ladder.x + 9)
        pygame.draw.line(
            surface, LADDER_DARK, (left + 2, top + 1), (left + 2, bottom + 2), 4
        )
        pygame.draw.line(
            surface, LADDER_DARK, (right + 2, top + 1), (right + 2, bottom + 2), 4
        )
        pygame.draw.line(surface, LADDER_COLOR, (left, top), (left, bottom), 3)
        pygame.draw.line(surface, LADDER_COLOR, (right, top), (right, bottom), 3)
        for y in range(top + 8, bottom - 3, 14):
            pygame.draw.line(surface, LADDER_COLOR, (left, y), (right, y), 3)
            pygame.draw.line(
                surface, (245, 198, 112), (left, y - 1), (right, y - 1), 1
            )

    def _draw_goal(self, surface, time, camera):
        screen_y = self.goal_y - camera
        if not (-80 <= screen_y <= HEIGHT + 80):
            return
        pulse = 0.5 + 0.5 * math.sin(time * 3.0)
        glow = pygame.Surface((110, 110), pygame.SRCALPHA)
        for radius in range(48, 8, -5):
            alpha = int((5 + pulse * 6) * (1 - radius / 55))
            pygame.draw.circle(
                glow, (*GOAL_GOLD, max(0, alpha)), (55, 55), radius
            )
        surface.blit(glow, (self.goal_x - 55, screen_y - 60))

        pygame.draw.rect(
            surface, (75, 52, 32), (self.goal_x - 26, screen_y - 8, 52, 8)
        )
        pygame.draw.rect(
            surface, (196, 143, 69), (self.goal_x - 28, screen_y - 10, 56, 3)
        )

        bob = math.sin(time * 2.2) * 2.0
        cx = round(self.goal_x)
        cy = round(screen_y - 29 + bob)
        pygame.draw.ellipse(surface, (160, 107, 37), (cx - 24, cy + 8, 48, 14))
        pygame.draw.ellipse(surface, GOAL_GOLD, (cx - 25, cy + 5, 50, 14))
        crown = [
            (cx - 14, cy + 10), (cx - 11, cy - 9),
            (cx + 9, cy - 9), (cx + 13, cy + 10),
        ]
        pygame.draw.polygon(surface, GOAL_GOLD, crown)
        pygame.draw.polygon(surface, GOAL_LIGHT, [
            (cx - 5, cy - 7), (cx + 7, cy - 7),
            (cx + 9, cy + 7), (cx + 2, cy + 7),
        ])
        pygame.draw.line(
            surface, (135, 83, 30), (cx - 13, cy + 5), (cx + 12, cy + 5), 3
        )
        for index in range(3):
            angle = time * 2 + index * 2.1
            sx = cx + math.cos(angle) * (34 + index * 4)
            sy = cy - 8 + math.sin(angle * 0.8) * 16
            pygame.draw.circle(
                surface, (255, 245, 190), (round(sx), round(sy)),
                1 + (index == 0),
            )

    def _draw_checkpoint(self, surface, checkpoint, camera, active):
        y = round(checkpoint.y - camera)
        x = round(checkpoint.x)
        color = CHECKPOINT_ACTIVE if active else CHECKPOINT_IDLE
        glow_color = (116, 215, 151) if active else (155, 135, 98)
        glow = pygame.Surface((54, 54), pygame.SRCALPHA)
        pygame.draw.circle(
            glow, (*glow_color, 38 if active else 18), (27, 27), 22
        )
        surface.blit(glow, (x - 27, y - 49))
        pygame.draw.line(surface, (57, 43, 31), (x, y - 2), (x, y - 42), 3)
        pygame.draw.line(surface, color, (x + 1, y - 4), (x + 1, y - 41), 1)
        pygame.draw.polygon(
            surface, color,
            [(x + 2, y - 41), (x + 24, y - 34), (x + 2, y - 27)],
        )
        pygame.draw.circle(surface, (255, 227, 145), (x, y - 44), 3)
        if active:
            label = font(10, True).render("КП", True, (10, 40, 22))
            surface.blit(label, (x + 7, y - 39))