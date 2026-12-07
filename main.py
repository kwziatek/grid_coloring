import pygame
import random
from collections import Counter

# 1. Initialize Pygame and create the window
pygame.init()
WIDTH, HEIGHT = 800, 600
SQUARE_WIDTH, SQUARE_HEIGHT = 20, 20
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("2D Territory")
clock = pygame.time.Clock()

# 2. Fonts, constants, and game state
font = pygame.font.SysFont("arial", 20, bold=True)
big_font = pygame.font.SysFont("arial", 42, bold=True)

ROUND_DURATION = 60.0
time_left = ROUND_DURATION
game_over = False

# Pre-allocate semi-transparent overlay for Game Over screen
overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
overlay.fill((0, 0, 0, 160))

# Player setup
player_pos = pygame.Vector2(WIDTH // 2, HEIGHT // 2)
player = pygame.Rect(int(player_pos.x), int(player_pos.y), SQUARE_WIDTH, SQUARE_HEIGHT)
speed = 150
player_color = (0, 172, 255)
player_trail_color = (0, 100, 180)

# Key: (grid_x, grid_y) tuple | Value: RGB color tuple of current owner
claimed_tiles = {}

# Enemy setup
enemy_speed = 200
enemy_configs = [
    ("Red", (50, 50), (255, 0, 0)),
    ("Green", (WIDTH - 70, 50), (0, 255, 32)),
    ("Yellow", (50, HEIGHT - 70), (255, 229, 0)),
    ("Purple", (WIDTH - 70, HEIGHT - 70), (185, 0, 255)),
]

enemies = []
for name, (x, y), color in enemy_configs:
    r, g, b = color
    start_dir = pygame.Vector2(random.choice([-1, 1]), random.choice([-1, 1])).normalize()
    enemies.append({
        "name": name,
        "pos": pygame.Vector2(x, y),
        "rect": pygame.Rect(x, y, SQUARE_WIDTH, SQUARE_HEIGHT),
        "color": color,
        "trail_color": (int(r * 0.6), int(g * 0.6), int(b * 0.6)),
        "dir": start_dir,
        "timer": random.uniform(0, 0.5),
    })

running = True
while running:
    dt = clock.tick(60) / 1000.0

    # 3. Handle events
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        if event.type == pygame.KEYDOWN and game_over and event.key == pygame.K_r:
            time_left = ROUND_DURATION
            game_over = False
            claimed_tiles.clear()
            player_pos.update(WIDTH // 2, HEIGHT // 2)
            player.topleft = (int(player_pos.x), int(player_pos.y))
            for enemy, (_, (sx, sy), _) in zip(enemies, enemy_configs):
                enemy["pos"].update(sx, sy)
                enemy["rect"].topleft = (sx, sy)
                enemy["dir"] = pygame.Vector2(random.choice([-1, 1]), random.choice([-1, 1])).normalize()

    # 4. Update game state
    if not game_over:
        time_left -= dt
        if time_left <= 0:
            time_left = 0
            game_over = True

        # Player movement
        keys = pygame.key.get_pressed()
        move_dir = pygame.Vector2(
            int(keys[pygame.K_RIGHT]) - int(keys[pygame.K_LEFT]),
            int(keys[pygame.K_DOWN]) - int(keys[pygame.K_UP])
        )
        if move_dir.length_squared() > 0:
            move_dir.normalize_ip()

        player_pos += move_dir * speed * dt
        player.topleft = (round(player_pos.x), round(player_pos.y))
        player.clamp_ip(screen.get_rect())

        if player.left == 0 or player.right == WIDTH:
            player_pos.x = player.x
        if player.top == 0 or player.bottom == HEIGHT:
            player_pos.y = player.y

        # Claim tile under player
        p_grid_x = (player.centerx // SQUARE_WIDTH) * SQUARE_WIDTH
        p_grid_y = (player.centery // SQUARE_HEIGHT) * SQUARE_HEIGHT
        claimed_tiles[(p_grid_x, p_grid_y)] = player_trail_color

        # Enemy movement & tile claiming
        for enemy in enemies:
            enemy["timer"] += dt
            if enemy["timer"] >= 0.5:
                enemy["timer"] = 0
                raw_dir = pygame.Vector2(random.choice([-1, 0, 1]), random.choice([-1, 0, 1]))
                if raw_dir.length_squared() > 0:
                    enemy["dir"] = raw_dir.normalize()

            enemy["pos"] += enemy["dir"] * enemy_speed * dt
            enemy["rect"].topleft = (round(enemy["pos"].x), round(enemy["pos"].y))

            if enemy["rect"].left < 0 or enemy["rect"].right > WIDTH:
                enemy["dir"].x *= -1
                enemy["rect"].clamp_ip(screen.get_rect())
                enemy["pos"].x = enemy["rect"].x

            if enemy["rect"].top < 0 or enemy["rect"].bottom > HEIGHT:
                enemy["dir"].y *= -1
                enemy["rect"].clamp_ip(screen.get_rect())
                enemy["pos"].y = enemy["rect"].y

            e_grid_x = (enemy["rect"].centerx // SQUARE_WIDTH) * SQUARE_WIDTH
            e_grid_y = (enemy["rect"].centery // SQUARE_HEIGHT) * SQUARE_HEIGHT
            claimed_tiles[(e_grid_x, e_grid_y)] = enemy["trail_color"]

    # 5. Draw everything
    screen.fill((0, 0, 0))

    # Claimed tiles
    for (gx, gy), color in claimed_tiles.items():
        pygame.draw.rect(screen, color, (gx, gy, SQUARE_WIDTH, SQUARE_HEIGHT))

    # Player and enemies
    pygame.draw.rect(screen, player_color, player)
    for enemy in enemies:
        pygame.draw.rect(screen, enemy["color"], enemy["rect"])

    # Live scoreboard (top-left)
    counts = Counter(claimed_tiles.values())
    scores = [("You", counts[player_trail_color], player_color)]
    for enemy in enemies:
        scores.append((enemy["name"], counts[enemy["trail_color"]], enemy["color"]))

    x_offset = 15
    for label, score, color in scores:
        text_surf = font.render(f"{label}: {score}", True, color)
        bg_rect = text_surf.get_rect(topleft=(x_offset, 10)).inflate(10, 6)
        pygame.draw.rect(screen, (15, 15, 20), bg_rect, border_radius=4)
        screen.blit(text_surf, (x_offset, 10))
        x_offset += bg_rect.width + 12

    # Countdown timer (top-right)
    timer_color = (255, 70, 70) if time_left <= 10 else (240, 240, 240)
    timer_surf = font.render(f"Time: {int(time_left) + 1 if time_left > 0 else 0}s", True, timer_color)
    timer_bg = timer_surf.get_rect(topright=(WIDTH - 15, 10)).inflate(12, 6)
    pygame.draw.rect(screen, (15, 15, 20), timer_bg, border_radius=4)
    screen.blit(timer_surf, timer_surf.get_rect(topright=(WIDTH - 15, 10)))

    # Game Over overlay
    if game_over:
        screen.blit(overlay, (0, 0))

        top_score = max(score for _, score, _ in scores)
        winners = [(name, color) for name, score, color in scores if score == top_score]

        if len(winners) == 1:
            win_name, win_color = winners[0]
            headline = f"{win_name} Wins! ({top_score} tiles)"
        else:
            win_color = (255, 255, 255)
            headline = f"Tie Game! ({top_score} tiles)"

        win_surf = big_font.render(headline, True, win_color)
        sub_surf = font.render("Press R to play again", True, (220, 220, 220))

        screen.blit(win_surf, win_surf.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 25)))
        screen.blit(sub_surf, sub_surf.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 25)))

    pygame.display.flip()

pygame.quit()