import pygame, math, random, sys
import numpy as np 
import os 

# --- INITIALIZATION ---
pygame.init() 
try:
    pygame.mixer.init()
    MIXER_INITIALIZED = True
except pygame.error:
    print("WARNING: Could not initialize sound mixer. Audio will be disabled.")
    MIXER_INITIALIZED = True # Keep True for internal checks, but log warning

# --- GLOBAL GAME STATE CONSTANTS ---
STATE_MENU = 0             
STATE_GAMEPLAY = 1         
STATE_TERMINAL_INPUT = 2   
STATE_GAMEOVER = 3         
STATE_WIN = 4              
STATE_SPIN_ENDING = 5      
STATE_SPACE_SHOOTER = 6      
STATE_SETTINGS = 7         
STATE_SECRET_INPUT = 8     

# The highest level state control (where we are overall)
game_state = STATE_MENU

# The inner state control (only used when game_state == STATE_GAMEPLAY)
current_level_inner_state = STATE_GAMEPLAY 

# --- FPS/SETTINGS VARIABLES ---
FPS_OPTIONS = [30, 60, 120]
current_fps_index = 1 # Default 60 FPS (index 1)

# --- LEVEL PROGRESSION VARIABLES ---
GAME_LEVELS = {
    '1': True, 
    '2': False, 
    '3': False, 
}
current_level_id = '1' 

# The list of selectable options on the main menu
main_menu_options = [
    'LEVEL 1: The Maze (Terminal Escape)', 
    'LEVEL 2: Dark Love (Monster Hunt)',
    'LEVEL 3: The Outside (Car/Shooter Test)',
    'SETTINGS',                       
    'SECRET CODE'                     
] 
# Map menu options to their action: level ID or new state
menu_options_actions = ['1', '2', '3', STATE_SETTINGS, STATE_SECRET_INPUT]

selected_menu_index = 0

# --- SCREEN SETUP ---
try:
    info = pygame.display.Info()
    WIDTH, HEIGHT = info.current_w, info.current_h
    screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.FULLSCREEN)
except pygame.error:
    WIDTH, HEIGHT = 800, 600
    screen = pygame.display.set_mode((WIDTH, HEIGHT)) 

pygame.display.set_caption("SHADOWLOVE: Unified Corruption") 
clock = pygame.time.Clock()
FPS = FPS_OPTIONS[current_fps_index] # Use the initial selected FPS

# --- CONSTANTS ---
WALL_SCALE = 2000; SPRITE_SCALE = 1000; MAX_VISIBILITY_DISTANCE = 7.0 
HORIZONTAL_RESOLUTION = 640; RAY_COUNT = HORIZONTAL_RESOLUTION; RAY_STEP_SIZE = WIDTH / RAY_COUNT 
MINI_MAP_SIZE = 250; MAP_UNIT_SIZE = 10

# --- COLORS & FONTS ---
BLACK = (0, 0, 0); WHITE = (255, 255, 255); RED = (200, 0, 0); GREEN = (0, 255, 0)
BLUE = (0, 0, 255); YELLOW = (255, 255, 0); GOLD = (255, 215, 0)
# L1 & L2 Colors
DARK_CEILING = (5, 5, 10); DARK_FLOOR = (10, 10, 15)
WALL_COLOR_X = (70, 15, 20); WALL_COLOR_Y = (50, 10, 15); MAP_WALL_COLOR = (70, 20, 30) 
# L3 Outside Colors
SKY_COLOR = (135, 206, 235)
GROUND_COLOR_NEAR = (0, 128, 0) 
GROUND_COLOR_FAR = (60, 100, 70) 

try:
    font_large = pygame.font.Font(None, 74)
    font_small = pygame.font.Font(None, 36)
    terminal_font_size = 30 
    terminal_font = pygame.font.Font(None, terminal_font_size)
    coord_font = pygame.font.Font(None, 24)
except:
    font_large = pygame.font.SysFont("Arial", 74); font_small = pygame.font.SysFont("Arial", 36)
    terminal_font = pygame.font.SysFont("Courier", 30); coord_font = pygame.font.SysFont("Courier", 24)

# --- SHARED GAME/PLAYER VARIABLES ---
px, py = 0, 0; angle = 0; FOV = math.pi / 3; PLAYER_RADIUS = 0.25
PLAYER_WALK_SPEED = 0.045; PLAYER_RUN_SPEED = 0.08; PLAYER_SPEED = PLAYER_WALK_SPEED
FLASHLIGHT_MAX_DIST = 5.0; FLASHLIGHT_BEAM_ANGLE = math.pi / 6; FLASHLIGHT_ON = True

# --- NARRATIVE & MESSAGE VARIABLES ---
current_message = ""; message_timer = 0; MESSAGE_DURATION = 3000
input_text = ""; TERMINAL_COMMAND = "sudo apt quit" 

# --- LEVEL 1 SPECIFIC VARIABLES ---
HAS_MAP = False; MAP_X, MAP_Y = 3.5, 1.5; TERMINAL_X, TERMINAL_Y = 10.5, 19.5 
TORCH_LIGHT_RADIUS = 3.0; TORCH_LIGHT_INTENSITY = 0.5; MAP_PICKUP_DISTANCE = 1.0; TORCHES = []
CINEMATIC_DURATION = 9000; SPIN_START_TIME = 0; float_height_offset = 0; end_scene_progress = 0.0

# --- LEVEL 2 SPECIFIC VARIABLES ---
MAX_STAMINA = 100; STAMINA = MAX_STAMINA; STAMINA_RUN_DRAIN = 1.0; STAMINA_TURN_DRAIN = 0.5
STAMINA_REGEN_RATE = 0.5; STAMINA_NV_DRAIN = 3.0; NIGHT_VISION_ON = False 
MONSTER_KILL_DISTANCE = 0.5; KEY_CARD_PICKUP_DISTANCE = 0.5; MONSTER_GROWL_DISTANCE = 3.0
MONSTER_SPEED = 0.005; monster_roam_direction = 0; monster_roam_angle = 0
ENDING_SEQUENCE_ACTIVE_L2 = False; ENDING_SEQUENCE_TIMER_L2 = 0; RUNNER_START_X = -50
RUNNER_END_X = WIDTH // 2 - 20; RUNNER_POS_X = RUNNER_START_X; RUNNER_POS_Y = HEIGHT // 2 + 50 

# --- LEVEL 3 / CAR / SHOOTER VARIABLES ---
CAR_SPEED_MULTIPLIER = 3.0
IN_CAR = False
CAR_IMG = None 
SHOOTER_TERMINAL_X, SHOOTER_TERMINAL_Y = 1.5, 8.5 # New position for shooter terminal

# --- SPACE SHOOTER VARIABLES ---
SHIPS_DESTROYED = 0
SHIPS_TO_WIN = 30
PLAYER_SHOOTER_X = 0; PLAYER_SHOOTER_Y = 0
BULLETS = []; ENEMIES = []
LAST_SHOT_TIME = 0; SHOOT_COOLDOWN = 300 # ms
SHIP_SIZE = 30; BULLET_SIZE = 5; ENEMY_SIZE = 25
PLAYER_SHOOTER_SPEED = 5; ENEMY_SPEED = 1.5


# --- WORLD MAPS ---
WORLD_MAP_1 = [
    "111111111111111111111", "100010001000100000001", "101110101010101111011",
    "100000100010100000001", "111111111010111111011", "100000000000000000001",
    "101111111111111111101", "100000000000000000001", "111011111111111111101",
    "100010000000000000001", "101110111111111111111", "100000000000000000001",
    "111111111110111111101", "100000000000100000001", "101111111111101111101",
    "100000000000000000001", "111011111111111111101", "100010000000000000001",
    "101110111111111111101", "100000000000000000001", "111111111111111111111"
]
WORLD_MAP_2 = [
    "1111111111111111", "1K00000100000001", "1011110001011101", "1010000101010101",
    "1010111101010101", "1000000100000001", "1111101111111011", "1M00000000000001",
    "1111111111111111"
]
# Updated Level 3 map with 'D' destructible walls and a 'T' terminal position
WORLD_MAP_3 = [ 
    "1111111111111111",
    "1D0000000000000D1",
    "1D0000000000000D1",
    "1D0000000000000D1",
    "1D0000000000000D1",
    "1D0000000000000D1",
    "1D0000000000000D1",
    "1D0000000000000D1",
    "1T0000000000000D1", # T is for the shooter terminal location
    "1111111111111111"
]
world_map = WORLD_MAP_1 # Current active map reference

# --- SHARED ASSET DEFINITIONS ---
SPRITES = []
Z_BUFFER = [float('inf')] * RAY_COUNT
MAP_IMG = None; TERMINAL_IMG = None; TORCH_IMG = None
MONSTER_IMG = None; KEY_CARD_IMG = None; CAR_IMG = None 
MAP_TYPE = "simple_map"; TERMINAL_TYPE = "terminal"; TORCH_TYPE = "torch"
MONSTER_TYPE = "monster"; KEY_CARD_TYPE = "key_card"
BACKGROUND_SOUND = None; BREATHING_SOUND = None
MONSTER_GROWL = None; SPLATTER_SOUND = None; WALKIE_TALKIE_SOUND = None
IS_WALKIE_TALKIE_PLACEHOLDER = False

# --- ASSET LOADING AND UTILITY ---
def create_placeholder_surface(width, height, color):
    surf = pygame.Surface((width, height), pygame.SRCALPHA).convert_alpha()
    surf.fill(color + (255,)) 
    return surf
    
def setup_common_assets():
    global MAP_IMG, TERMINAL_IMG, TORCH_IMG, MONSTER_IMG, KEY_CARD_IMG, CAR_IMG
    MAP_IMG = create_placeholder_surface(40, 40, GREEN); TERMINAL_IMG = create_placeholder_surface(32, 32, YELLOW) 
    TORCH_IMG = create_placeholder_surface(16, 16, (255, 150, 0)) 
    MONSTER_IMG = create_placeholder_surface(64, 64, RED); KEY_CARD_IMG = create_placeholder_surface(32, 32, BLUE)
    CAR_IMG = create_placeholder_surface(64, 32, (100, 100, 100)) # Rough Car placeholder
setup_common_assets() 

def render_line(surface, font, text, pos, color):
    text_surface = font.render(text, True, color)
    surface.blit(text_surface, pos)

def draw_message():
    global current_message, message_timer
    if current_message and pygame.time.get_ticks() < message_timer:
        text_surface = font_small.render(current_message, True, WHITE)
        text_rect = text_surface.get_rect(center=(WIDTH // 2, HEIGHT - 50))
        screen.blit(text_surface, text_rect)

def stop_music():
    if MIXER_INITIALIZED: pygame.mixer.stop()

def check_wall(x, y, radius=0.0):
    global world_map
    map_w = len(world_map[0]) if isinstance(world_map[0], str) else len(world_map[0])
    map_h = len(world_map)
    
    # '1' are hard walls. 'D' are destructible walls.
    WALL_TYPES = ['1'] 
    
    # If not in car, 'D' walls also stop movement.
    if current_level_id != '3' or not IN_CAR:
        WALL_TYPES.append('D') 
        
    points_to_check = [(x, y)]
    if radius > 0.0:
        points_to_check = [
            (x + radius, y + radius), (x - radius, y + radius), 
            (x + radius, y - radius), (x - radius, y - radius)
        ]
        
    for check_x, check_y in points_to_check:
        map_x = int(check_x); map_y = int(check_y)
        
        if 0 <= map_y < map_h and 0 <= map_x < map_w:
            cell = world_map[map_y][map_x] # Works for string or list of chars
            
            # --- BREAKABLE WALL LOGIC ---
            if current_level_id == '3' and IN_CAR and cell == 'D':
                # Mutate to empty space. world_map is already a list of lists in L3.
                world_map[map_y][map_x] = '0' 
                global current_message, message_timer
                current_message = "CRASH! Destructible wall broken!"
                message_timer = pygame.time.get_ticks() + 1500
                return False # Allow movement through the now-broken wall
            # ---------------------------
            
            if cell in WALL_TYPES: return True
            
        elif not (0 <= map_y < map_h and 0 <= map_x < map_w):
             return True 
    return False

# --- DUMMY FUNCTIONS FOR LEVEL 2 STAMINA/MONSTER (for code completeness) ---
def update_stamina(dt, keys, is_moving):
    global STAMINA, PLAYER_SPEED, NIGHT_VISION_ON
    
    if is_moving and keys[pygame.K_SPACE] and STAMINA > 0:
        PLAYER_SPEED = PLAYER_RUN_SPEED
        STAMINA -= STAMINA_RUN_DRAIN * dt * 60
    elif STAMINA < MAX_STAMINA and not keys[pygame.K_SPACE]:
        PLAYER_SPEED = PLAYER_WALK_SPEED
        STAMINA += STAMINA_REGEN_RATE * dt * 60
    else:
        PLAYER_SPEED = PLAYER_WALK_SPEED
        
    if NIGHT_VISION_ON:
        STAMINA -= STAMINA_NV_DRAIN * dt * 60
        if STAMINA <= 0:
            NIGHT_VISION_ON = False
            
    STAMINA = max(0, min(MAX_STAMINA, STAMINA))

def update_monster_ai(dt):
    # Dummy function for L2 monster logic
    pass
    
def draw_stamina_bar():
    bar_width = 200; bar_height = 20; padding = 10
    x = WIDTH - bar_width - padding; y = HEIGHT - bar_height - padding
    
    fill_width = int((STAMINA / MAX_STAMINA) * bar_width)
    
    pygame.draw.rect(screen, BLACK, (x, y, bar_width, bar_height))
    pygame.draw.rect(screen, RED, (x, y, fill_width, bar_height))
    pygame.draw.rect(screen, WHITE, (x, y, bar_width, bar_height), 1)

    text_color = GREEN if NIGHT_VISION_ON else WHITE
    render_line(screen, coord_font, "STAMINA", (x - 80, y), text_color)
    if NIGHT_VISION_ON:
        render_line(screen, coord_font, "NV ON", (x - 80, y + 20), (0, 255, 255))

def draw_game_over():
    screen.fill(BLACK)
    render_line(screen, font_large, "GAME OVER", (WIDTH//2 - 150, HEIGHT//3), RED)
    render_line(screen, font_small, "The Monster found you. Press R to restart Level 2.", (WIDTH//2 - 300, HEIGHT//3 + 100), WHITE)

# --- DUMMY FUNCTIONS FOR LEVEL 1 CINEMATIC ---
def draw_terminal_input():
    screen.fill(BLACK)
    title_text = "TERMINAL ACCESS"
    render_line(screen, font_large, title_text, (WIDTH // 2 - font_large.size(title_text)[0] // 2, HEIGHT // 4), YELLOW)

    prompt_text = "CMD> " + input_text + "_"
    render_line(screen, terminal_font, prompt_text, (WIDTH // 4, HEIGHT // 2), WHITE)
    
    info_text = "Enter 'sudo apt quit' to escape. ESC to cancel."
    render_line(screen, font_small, info_text, (WIDTH // 2 - font_small.size(info_text)[0] // 2, HEIGHT * 3 // 4), YELLOW)

def start_spin_ending():
    global current_level_inner_state, SPIN_START_TIME, current_message, message_timer
    current_level_inner_state = STATE_SPIN_ENDING
    SPIN_START_TIME = pygame.time.get_ticks()
    current_message = "Initiating Escape Sequence..."
    message_timer = pygame.time.get_ticks() + 3000

def draw_seamless_ending():
    global angle, end_scene_progress, float_height_offset
    elapsed_time = pygame.time.get_ticks() - SPIN_START_TIME
    
    end_scene_progress = min(1.0, elapsed_time / CINEMATIC_DURATION)
    
    angle += math.pi * 0.005 * (elapsed_time / 1000) 
    
    float_speed = math.sin(pygame.time.get_ticks() / 500) * 0.05
    float_height_offset += float_speed
    
    if end_scene_progress >= 1.0:
        handle_level_1_completion()

# --- RAYCASTING AND SHADING (COMBINED L1, L2 & L3) ---

def calculate_shading(distance, ray_angle, hit_x, hit_y):
    base_shading_factor = min(1.0, distance / MAX_VISIBILITY_DISTANCE) 
    light_factor = 0.0
    
    # ... (existing shading logic for L1/L2)
    if current_level_id == '1' or current_level_id == '2':
        if FLASHLIGHT_ON:
            ray_player_angle_diff = angle - ray_angle
            ray_player_angle_diff = (ray_player_angle_diff + math.pi) % (2 * math.pi) - math.pi 
            angular_falloff = max(0.0, 1.0 - (ray_player_angle_diff / FLASHLIGHT_BEAM_ANGLE)**2)
            if distance < FLASHLIGHT_MAX_DIST: 
                distance_falloff = max(0.0, 1.0 - (distance / FLASHLIGHT_MAX_DIST)**2) 
                light_factor += 0.7 * angular_falloff * distance_falloff 
        if current_level_id == '1':
            for torch_x, torch_y in TORCHES:
                dist_to_torch = math.sqrt((hit_x - torch_x)**2 + (hit_y - torch_y)**2)
                if dist_to_torch < TORCH_LIGHT_RADIUS:
                    torch_falloff = max(0.0, 1.0 - (dist_to_torch / TORCH_LIGHT_RADIUS)**2)
                    light_factor += 0.5 * torch_falloff 
    
    elif current_level_id == '3':
        base_shading_factor = min(1.0, distance / (MAX_VISIBILITY_DISTANCE * 1.5)) 
    
    final_shading = max(0.0, base_shading_factor - light_factor)
    return final_shading

def apply_shading_to_surface(surface, shading_factor):
    if shading_factor <= 0.0: return surface
    shade = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
    alpha = int(255 * min(1.0, shading_factor)) 
    shade.fill((0, 0, 0, alpha))
    shaded_surface = surface.copy()
    shaded_surface.blit(shade, (0, 0))
    return shaded_surface

def cast_ray_dda(ray_angle):
    ray_dir_x = math.cos(ray_angle); ray_dir_y = math.sin(ray_angle)
    map_x = int(px); map_y = int(py)
    delta_dist_x = abs(1 / ray_dir_x) if ray_dir_x != 0 else float('inf')
    delta_dist_y = abs(1 / ray_dir_y) if ray_dir_y != 0 else float('inf')

    if ray_dir_x < 0: step_x = -1; side_dist_x = (px - map_x) * delta_dist_x
    else: step_x = 1; side_dist_x = (map_x + 1.0 - px) * delta_dist_x
    if ray_dir_y < 0: step_y = -1; side_dist_y = (py - map_y) * delta_dist_y
    else: step_y = 1; side_dist_y = (map_y + 1.0 - py) * delta_dist_y

    hit = False; distance = 0
    
    max_d = MAX_VISIBILITY_DISTANCE
    if current_level_id == '1' and current_level_inner_state == STATE_SPIN_ENDING:
        collapse_factor = min(1.0, max(0.0, (end_scene_progress - 0.75) / 0.25))
        max_d = MAX_VISIBILITY_DISTANCE * (1.0 - collapse_factor * 0.95)
    elif current_level_id == '3':
        max_d = MAX_VISIBILITY_DISTANCE * 1.5 

    while not hit and distance < max_d:
        if side_dist_x < side_dist_y:
            side_dist_x += delta_dist_x; map_x += step_x; side = 0
            distance = side_dist_x - delta_dist_x
        else:
            side_dist_y += delta_dist_y; map_y += step_y; side = 1
            distance = side_dist_y - delta_dist_y

        if 0 <= map_y < len(world_map) and 0 <= map_x < len(world_map[0]):
            # Check for hard walls ('1') or destructible walls ('D')
            if world_map[map_y][map_x] in ['1', 'D']: hit = True

    if distance > max_d: return max_d, BLACK, 0, 0, 0 
        
    # Calculate exact hit point for shading/texture
    if side == 0:
        perp_wall_dist = (map_x - px + (1 - step_x) / 2) / ray_dir_x
        hit_y = py + perp_wall_dist * ray_dir_y
        hit_x = map_x + (1 - step_x) / 2 
    else:
        perp_wall_dist = (map_y - py + (1 - step_y) / 2) / ray_dir_y
        hit_x = px + perp_wall_dist * ray_dir_x
        hit_y = map_y + (1 - step_y) / 2
        
    wall_x = hit_x if side == 1 else hit_y; wall_x -= math.floor(wall_x) 
    texture_check = (wall_x // 0.5) % 2 == 0 
    
    # Wall color: D walls are brown (like dirt/rubble)
    if current_level_id == '3' and world_map[map_y][map_x] == 'D':
        base_color = (139, 69, 19)
    elif side == 0: base_color = WALL_COLOR_X
    else: base_color = WALL_COLOR_Y
    
    wall_color = (base_color[0] + 5, base_color[1] + 5, base_color[2] + 5) if texture_check else base_color
    return perp_wall_dist, wall_color, 0, hit_x, hit_y 

def draw_sprites():
    sprites_to_render = []
    
    global Z_BUFFER
    if len(Z_BUFFER) != RAY_COUNT: Z_BUFFER = [float('inf')] * RAY_COUNT
        
    for sx, sy, img, type_id in SPRITES:
        dx = sx - px; dy = sy - py; dist = math.sqrt(dx**2 + dy**2)
        
        max_sprite_dist = MAX_VISIBILITY_DISTANCE * 1.5 if current_level_id == '3' else MAX_VISIBILITY_DISTANCE
        if dist > max_sprite_dist or dist < 0.1: continue
        
        sprite_angle = math.atan2(dy, dx)
        angle_diff = angle - sprite_angle
        angle_diff = (angle_diff + math.pi) % (2 * math.pi) - math.pi 

        if abs(angle_diff) < FOV / 2 + 0.1:
            correct_dist = dist * math.cos(angle_diff); 
            if correct_dist < 0.01: correct_dist = 0.01
            sprite_height = SPRITE_SCALE / correct_dist 
            sprite_width = sprite_height * (img.get_width() / img.get_height()) 
            angle_offset = angle_diff + FOV / 2
            x_on_screen = angle_offset * (WIDTH / FOV) 
            x_screen_pos = int(x_on_screen - sprite_width / 2)
            y_screen_pos = int(HEIGHT / 2 - sprite_height / 2) 
            shading_factor = calculate_shading(correct_dist, ray_angle=sprite_angle, hit_x=sx, hit_y=sy)
            shaded_img = apply_shading_to_surface(img, shading_factor)
            sprites_to_render.append((correct_dist, shaded_img, sprite_width, sprite_height, x_screen_pos, y_screen_pos, img.get_width(), img.get_height(), type_id))

    sprites_to_render.sort(key=lambda item: item[0], reverse=True)

    for dist, shaded_img, width_float, height_float, x_pos_int, y_pos_int, original_img_w, original_img_h, type_id in sprites_to_render:
        start_col = max(0, x_pos_int); end_col = min(WIDTH, int(x_pos_int + width_float))
        if width_float <= 0: continue
        scale_factor = original_img_w / width_float 
        for col_x in range(start_col, end_col):
            wall_index = int(col_x * RAY_COUNT / WIDTH); wall_index = min(RAY_COUNT - 1, max(0, wall_index)) 
            
            if wall_index < RAY_COUNT and Z_BUFFER[wall_index] > dist:
                col_offset = col_x - x_pos_int; img_col = int(col_offset * scale_factor)
                img_col = max(0, min(original_img_w - 1, img_col))
                try:
                    col_surface = shaded_img.subsurface(pygame.Rect(img_col, 0, 1, original_img_h))
                except ValueError: continue 
                scaled_col = pygame.transform.scale(col_surface, (1, int(height_float)))
                screen.blit(scaled_col, (col_x, y_pos_int))

# --- MAP DRAWING (L1, L2 & L3) ---

def draw_map(show_full=False):
    # Use the current global map (which is a list of lists of chars for L3)
    map_ref = world_map 
    MAP_W = len(map_ref[0]) if map_ref and map_ref[0] else 0
    MAP_H = len(map_ref)

    if show_full:
        MAP_UNIT_SIZE_CALC = min((WIDTH - 20) // MAP_W, (HEIGHT - 20) // MAP_H)
        map_rect = pygame.Rect(10, 10, MAP_W * MAP_UNIT_SIZE_CALC, MAP_H * MAP_UNIT_SIZE_CALC)
    else:
        MAP_UNIT_SIZE_CALC = MAP_UNIT_SIZE 
        map_rect = pygame.Rect(10, 10, MAP_W * MAP_UNIT_SIZE_CALC, MAP_H * MAP_UNIT_SIZE_CALC)
        map_rect.h = min(map_rect.h, MINI_MAP_SIZE)
        map_rect.w = min(map_rect.w, MINI_MAP_SIZE)

    pygame.draw.rect(screen, BLACK, map_rect); pygame.draw.rect(screen, WHITE, map_rect, 1)

    map_draw_offset_x = 0; map_draw_offset_y = 0
    if not show_full:
        center_x_pixel = map_rect.width // 2; center_y_pixel = map_rect.height // 2
        map_draw_offset_x = int(center_x_pixel - px * MAP_UNIT_SIZE_CALC)
        map_draw_offset_y = int(center_y_pixel - py * MAP_UNIT_SIZE_CALC)

    for y in range(MAP_H):
        for x in range(MAP_W):
            cell_x = x * MAP_UNIT_SIZE_CALC + map_draw_offset_x
            cell_y = y * MAP_UNIT_SIZE_CALC + map_draw_offset_y
            if not show_full and not (map_rect.collidepoint(cell_x, cell_y)): continue

            cell = map_ref[y][x]
            cell_rect = pygame.Rect(cell_x, cell_y, MAP_UNIT_SIZE_CALC, MAP_UNIT_SIZE_CALC)
            
            if cell == '1': pygame.draw.rect(screen, MAP_WALL_COLOR, cell_rect)
            elif cell == 'D': pygame.draw.rect(screen, (139, 69, 19), cell_rect) # Brown for destructible wall
            
            for sx, sy, img, type_id in SPRITES:
                if int(sx) == x and int(sy) == y:
                    color = GREEN if type_id == MAP_TYPE else YELLOW if type_id == TERMINAL_TYPE else (255, 150, 0) if type_id == TORCH_TYPE else RED if type_id == MONSTER_TYPE else BLUE
                    if type_id == "car": color = (100, 100, 100) # Gray for car
                    if type_id == "shooter_terminal": color = (0, 255, 255) # Cyan for new terminal
                    
                    dot_size = MAP_UNIT_SIZE_CALC // 3
                    dot_x = int(sx * MAP_UNIT_SIZE_CALC + map_draw_offset_x)
                    dot_y = int(sy * MAP_UNIT_SIZE_CALC + map_draw_offset_y)
                    pygame.draw.circle(screen, color, (dot_x, dot_y), dot_size)

    # Player dot
    player_x_on_map = int(px * MAP_UNIT_SIZE_CALC + map_draw_offset_x)
    player_y_on_map = int(py * MAP_UNIT_SIZE_CALC + map_draw_offset_y)
    pygame.draw.circle(screen, RED, (player_x_on_map, player_y_on_map), MAP_UNIT_SIZE_CALC // 3)
    line_len = MAP_UNIT_SIZE_CALC * 1.5
    line_end_x = player_x_on_map + int(math.cos(angle) * line_len)
    line_end_y = player_y_on_map + int(math.sin(angle) * line_len)
    pygame.draw.line(screen, WHITE, (player_x_on_map, player_y_on_map), (line_end_x, line_end_y), 2)
    
    if not show_full:
        coord_text = f"X:{px:.1f} Y:{py:.1f}"
        render_line(screen, coord_font, coord_text, (map_rect.right + 10, map_rect.y), WHITE)


# --- LEVEL 3 SPECIFIC FUNCTIONS (Outside World) ---

def draw_level_3_scene():
    center_y = HEIGHT // 2
    
    # 1. Draw Sky 
    for y in range(center_y):
        shade_factor = y / center_y 
        R = int(SKY_COLOR[0] * shade_factor)
        G = int(SKY_COLOR[1] * shade_factor)
        B = int(SKY_COLOR[2] * shade_factor)
        pygame.draw.line(screen, (R, G, B), (0, y), (WIDTH, y))

    # 2. Draw Ground 
    for y in range(center_y, HEIGHT):
        dist_norm = (y - center_y) / (HEIGHT - center_y)
        shading = 1.0 - dist_norm ** 0.5 
        
        R = int(GROUND_COLOR_NEAR[0] * dist_norm + GROUND_COLOR_FAR[0] * shading)
        G = int(GROUND_COLOR_NEAR[1] * dist_norm + GROUND_COLOR_FAR[1] * shading)
        B = int(GROUND_COLOR_NEAR[2] * dist_norm + GROUND_COLOR_FAR[2] * shading)
        
        R = max(0, min(255, R)); G = max(0, min(255, G)); B = max(0, min(255, B))
        pygame.draw.line(screen, (R, G, B), (0, y), (WIDTH, y))

# --- SPACE SHOOTER FUNCTIONS (abbreviated for brevity, logic remains) ---

def reset_space_shooter():
    global game_state, current_level_id, SHIPS_DESTROYED, PLAYER_SHOOTER_X, PLAYER_SHOOTER_Y, BULLETS, ENEMIES, LAST_SHOT_TIME, current_message, message_timer
    game_state = STATE_SPACE_SHOOTER
    SHIPS_DESTROYED = 0
    PLAYER_SHOOTER_X = WIDTH // 2
    PLAYER_SHOOTER_Y = HEIGHT - 50
    BULLETS = []
    ENEMIES = []
    LAST_SHOT_TIME = pygame.time.get_ticks()
    
    for _ in range(5): add_enemy()
    
    current_message = f"Space Shooter: Destroy {SHIPS_TO_WIN} enemy ships!"
    message_timer = pygame.time.get_ticks() + 4000
    pygame.mouse.set_visible(True)

def add_enemy():
    global ENEMIES
    ENEMIES.append({
        'x': random.randint(ENEMY_SIZE, WIDTH - ENEMY_SIZE),
        'y': random.randint(ENEMY_SIZE, HEIGHT // 3),
        'dx': random.choice([-ENEMY_SPEED, ENEMY_SPEED]),
        'dy': random.choice([-ENEMY_SPEED, ENEMY_SPEED]),
    })

def transition_to_space_shooter():
    global current_message, message_timer
    stop_music()
    reset_space_shooter()

def update_space_shooter(dt):
    global PLAYER_SHOOTER_X, BULLETS, ENEMIES, SHIPS_DESTROYED, LAST_SHOT_TIME, game_state, current_level_id
    
    keys = pygame.key.get_pressed()
    
    # Player Movement
    if keys[pygame.K_a]: PLAYER_SHOOTER_X -= PLAYER_SHOOTER_SPEED
    if keys[pygame.K_d]: PLAYER_SHOOTER_X += PLAYER_SHOOTER_SPEED
    PLAYER_SHOOTER_X = max(SHIP_SIZE//2, min(WIDTH - SHIP_SIZE//2, PLAYER_SHOOTER_X))
    
    # Shooting
    current_time = pygame.time.get_ticks()
    if (keys[pygame.K_SPACE] or pygame.mouse.get_pressed()[0]) and current_time - LAST_SHOT_TIME > SHOOT_COOLDOWN:
        BULLETS.append({
            'x': PLAYER_SHOOTER_X, 
            'y': PLAYER_SHOOTER_Y,
            'dy': -10
        })
        LAST_SHOT_TIME = current_time
    
    # Bullet/Enemy Update & Collision
    new_bullets = []; new_enemies = []
    
    # Move bullets
    for b in BULLETS:
        b['y'] += b['dy']
        if b['y'] > 0: new_bullets.append(b)
        
    # Move enemies
    for e in ENEMIES:
        e['x'] += e['dx']
        e['y'] += e['dy'] * dt * 60 * 0.5 
        
        # Enemy Boundary Bounce
        if e['x'] < ENEMY_SIZE // 2 or e['x'] > WIDTH - ENEMY_SIZE // 2: e['dx'] *= -1
        if e['y'] < ENEMY_SIZE // 2 or e['y'] > HEIGHT // 3: e['dy'] *= -1
        
        is_hit = False
        # Collision Check
        bullets_to_remove = []
        for b in new_bullets:
            if math.hypot(e['x'] - b['x'], e['y'] - b['y']) < ENEMY_SIZE // 2 + BULLET_SIZE // 2:
                is_hit = True
                bullets_to_remove.append(b)
                SHIPS_DESTROYED += 1
                break
        
        for b_r in bullets_to_remove:
            if b_r in new_bullets: new_bullets.remove(b_r)
        
        if not is_hit: new_enemies.append(e)

    BULLETS = new_bullets
    ENEMIES = new_enemies
    
    # Enemy Spawning
    if SHIPS_DESTROYED < SHIPS_TO_WIN and len(ENEMIES) < 10 and random.random() < 0.02 * dt * 60:
        add_enemy()
        
    # Win Condition
    if SHIPS_DESTROYED >= SHIPS_TO_WIN:
        game_state = STATE_WIN
        current_level_id = 'space_shooter_win' 

def draw_space_shooter():
    screen.fill(BLACK)
    
    # Draw Background (simple star field)
    for _ in range(30): # Draw fewer stars per frame for less flicker
        star_x = random.randint(0, WIDTH)
        star_y = random.randint(0, HEIGHT)
        screen.set_at((star_x, star_y), WHITE)
        
    # Draw Player (simple triangle spaceship)
    player_points = [
        (PLAYER_SHOOTER_X, PLAYER_SHOOTER_Y - SHIP_SIZE//2),
        (PLAYER_SHOOTER_X - SHIP_SIZE//2, PLAYER_SHOOTER_Y + SHIP_SIZE//2),
        (PLAYER_SHOOTER_X + SHIP_SIZE//2, PLAYER_SHOOTER_Y + SHIP_SIZE//2)
    ]
    pygame.draw.polygon(screen, GREEN, player_points)
    
    # Draw Bullets
    for b in BULLETS:
        pygame.draw.circle(screen, YELLOW, (int(b['x']), int(b['y'])), BULLET_SIZE)
        
    # Draw Enemies
    for e in ENEMIES:
        pygame.draw.rect(screen, RED, (int(e['x'] - ENEMY_SIZE//2), int(e['y'] - ENEMY_SIZE//2), ENEMY_SIZE, ENEMY_SIZE))
        
    # Draw HUD
    score_text = f"Ships Destroyed: {SHIPS_DESTROYED} / {SHIPS_TO_WIN}"
    render_line(screen, font_small, score_text, (10, 10), WHITE)


# --- LEVEL RESET/SETUP FUNCTIONS ---

def reset_level_1():
    global px, py, angle, world_map, SPRITES, current_level_inner_state, HAS_MAP, float_height_offset, ENDING_SEQUENCE_ACTIVE_L2, FLASHLIGHT_ON, FOV, current_message, message_timer
    current_level_inner_state = STATE_GAMEPLAY
    # L1 uses string-list map
    world_map = WORLD_MAP_1
    px, py = 1.5, 1.5; angle = math.pi / 2; FOV = math.pi / 3
    HAS_MAP = False; float_height_offset = 0; ENDING_SEQUENCE_ACTIVE_L2 = False; FLASHLIGHT_ON = True
    
    SPRITES = []
    if not HAS_MAP: SPRITES.append((MAP_X, MAP_Y, MAP_IMG, MAP_TYPE))
    SPRITES.append((TERMINAL_X, TERMINAL_Y, TERMINAL_IMG, TERMINAL_TYPE))
    global TORCHES 
    TORCHES = [(1.5, 6.5), (4.5, 1.5), (9.5, 3.5), (17.5, 3.5), (15.5, 7.5), (10.5, 14.5), (18.5, 15.5), (TERMINAL_X, TERMINAL_Y - 1.5)] 
    for tx, ty in TORCHES: SPRITES.append((tx, ty, TORCH_IMG, TORCH_TYPE))
    
    current_message = "Level 1: The Maze. Find the Map, then the Terminal. (Press P to view map after pickup)"
    message_timer = pygame.time.get_ticks() + 7000
    stop_music()

def reset_level_2():
    global px, py, angle, world_map, SPRITES, current_level_inner_state, STAMINA, PLAYER_SPEED, FLASHLIGHT_ON, NIGHT_VISION_ON, monster_roam_direction, monster_roam_angle, ENDING_SEQUENCE_ACTIVE_L2, FOV, current_message, message_timer, RUNNER_POS_X, HAS_MAP
    current_level_inner_state = STATE_GAMEPLAY
    # L2 uses string-list map
    world_map = WORLD_MAP_2
    px, py = 14.5, 7.5; angle = math.pi; FOV = math.pi / 3
    STAMINA = MAX_STAMINA; PLAYER_SPEED = PLAYER_WALK_SPEED; FLASHLIGHT_ON = True; NIGHT_VISION_ON = False 
    ENDING_SEQUENCE_ACTIVE_L2 = False
    RUNNER_POS_X = RUNNER_START_X 
    
    HAS_MAP = True # Level 2 now has a map by default

    SPRITES = []
    for y, row in enumerate(world_map):
        for x, char in enumerate(row):
            if char == 'M': SPRITES.append((x + 0.5, y + 0.5, MONSTER_IMG, MONSTER_TYPE))
            elif char == 'K': SPRITES.append((x + 0.5, y + 0.5, KEY_CARD_IMG, KEY_CARD_TYPE))
            
    monster_roam_direction = 0; monster_roam_angle = 0
    
    current_message = "Level 2: Dark Love. Find the Key Card. Beware the Creature. (Space to Run, F for Flashlight, G for NV. P for Map is now available.)"
    message_timer = pygame.time.get_ticks() + 7000

def reset_level_3():
    global px, py, angle, world_map, SPRITES, current_level_inner_state, FLASHLIGHT_ON, FOV, current_message, message_timer, IN_CAR, CAR_IMG, SHOOTER_TERMINAL_X, SHOOTER_TERMINAL_Y
    current_level_inner_state = STATE_GAMEPLAY
    
    # L3 uses mutable list-of-lists map for wall breaking
    world_map = [list(row) for row in WORLD_MAP_3]
    
    px, py = 8.0, 8.0; angle = math.pi / 2; FOV = math.pi / 3
    FLASHLIGHT_ON = False; IN_CAR = False 
    
    # Placeholder for Car and Terminal
    SHOOTER_TERMINAL_IMG = create_placeholder_surface(32, 32, (0, 255, 255)) 
    SHOOTER_TERMINAL_TYPE = "shooter_terminal"
    CAR_START_X, CAR_START_Y = 8.0, 5.0
    
    SPRITES = [] 
    SPRITES.append((CAR_START_X, CAR_START_Y, CAR_IMG, "car"))
    SPRITES.append((SHOOTER_TERMINAL_X, SHOOTER_TERMINAL_Y, SHOOTER_TERMINAL_IMG, SHOOTER_TERMINAL_TYPE))
    
    current_message = "Level 3: The Outside. Find and enter the rough Car (E) to CRASH through the brown destructible walls ('D' on map) and find the terminal."
    message_timer = pygame.time.get_ticks() + 7000
    stop_music()


# --- MENU AND TRANSITION FUNCTIONS ---

def draw_main_menu():
    screen.fill(BLACK)
    
    title_text = "SHADOWLOVE: CORRUPTION"
    render_line(screen, font_large, title_text, 
                (WIDTH // 2 - font_large.size(title_text)[0] // 2, HEIGHT // 4), GOLD)

    start_y = HEIGHT // 2 - 50
    
    for i, option_text in enumerate(main_menu_options):
        # Determine if it's a level option (0, 1, 2)
        if i < 3:
            level_id = menu_options_actions[i]
            is_unlocked = GAME_LEVELS.get(level_id, False)
            status = "UNLOCKED" if is_unlocked else "LOCKED"
            status_color = GREEN if is_unlocked else (100, 100, 100)
            
            # Extract name and format the text for levels
            name = option_text.split(': ')[1].split(' -')[0]
            display_text = f"LEVEL {level_id}: {name} - ({status})"
        
        else: # Settings or Secret Code
            display_text = option_text
            status_color = WHITE
            if option_text == 'SETTINGS':
                global FPS_OPTIONS, current_fps_index
                display_text += f" (Current FPS: {FPS_OPTIONS[current_fps_index]})"

        if i == selected_menu_index:
            display_color = WHITE
            arrow_x = WIDTH // 4 - 50
            render_line(screen, font_small, ">", (arrow_x, start_y + i * 50), WHITE)
        else:
            display_color = status_color
            
        render_line(screen, font_small, display_text, (WIDTH // 4, start_y + i * 50), display_color)

    render_line(screen, font_small, "Use UP/DOWN arrows to select, ENTER to launch. ESC to Quit.", 
                (WIDTH // 2 - font_small.size("Use UP/DOWN arrows to select, ENTER to launch. ESC to Quit.")[0] // 2, HEIGHT - 100), YELLOW)
    draw_message()

def draw_settings_menu():
    screen.fill(BLACK)
    title_text = "SETTINGS"
    render_line(screen, font_large, title_text, (WIDTH // 2 - font_large.size(title_text)[0] // 2, HEIGHT // 4), GOLD)

    start_y = HEIGHT // 2
    
    # FPS Option
    fps_text = f"FRAMES PER SECOND: < {FPS_OPTIONS[current_fps_index]} >"
    render_line(screen, font_small, fps_text, (WIDTH // 4, start_y), WHITE)
    
    # Back Option
    back_text = "BACK TO MAIN MENU"
    
    # Highlight logic based on selection
    relative_index = selected_menu_index - 3 
    
    if relative_index == 0:
        render_line(screen, font_small, ">", (WIDTH // 4 - 50, start_y), WHITE)
    elif relative_index == 1:
        render_line(screen, font_small, ">", (WIDTH // 4 - 50, start_y + 50), WHITE)

    render_line(screen, font_small, back_text, (WIDTH // 4, start_y + 50), WHITE)

def draw_secret_input():
    screen.fill(BLACK)
    title_text = "ENTER SECRET CODE"
    render_line(screen, font_large, title_text, (WIDTH // 2 - font_large.size(title_text)[0] // 2, HEIGHT // 4), RED)

    prompt_text = "CODE: " + input_text + "_"
    render_line(screen, terminal_font, prompt_text, (WIDTH // 4, HEIGHT // 2), WHITE)
    
    info_text = "Press ENTER to submit, ESC to cancel."
    render_line(screen, font_small, info_text, (WIDTH // 2 - font_small.size(info_text)[0] // 2, HEIGHT * 3 // 4), YELLOW)

def load_level(level_id):
    global game_state, current_level_id
    if GAME_LEVELS.get(level_id) == True:
        current_level_id = level_id
        game_state = STATE_GAMEPLAY
        if level_id == '1': reset_level_1()
        elif level_id == '2': reset_level_2()
        elif level_id == '3': reset_level_3()
    else:
        global current_message, message_timer
        current_message = f"Level {level_id} is LOCKED. Complete the previous level first."
        message_timer = pygame.time.get_ticks() + 3000

def handle_level_1_completion():
    global game_state, GAME_LEVELS, selected_menu_index, current_level_inner_state, current_message, message_timer
    stop_music()
    GAME_LEVELS['2'] = True
    game_state = STATE_MENU
    current_level_inner_state = STATE_GAMEPLAY
    selected_menu_index = menu_options_actions.index('2') 
    current_message = f"Level 1 Completed! Level 2 Unlocked!"
    message_timer = pygame.time.get_ticks() + 5000

def handle_level_2_completion():
    global current_level_inner_state, ENDING_SEQUENCE_ACTIVE_L2, ENDING_SEQUENCE_TIMER_L2, RUNNER_POS_X, current_message
    current_level_inner_state = STATE_GAMEPLAY 
    ENDING_SEQUENCE_ACTIVE_L2 = True
    current_message = "Yes! Key Card Retrieved!"
    ENDING_SEQUENCE_TIMER_L2 = pygame.time.get_ticks() + 4000 
    RUNNER_POS_X = RUNNER_START_X

def handle_level_2_end_screen():
    global current_level_inner_state, GAME_LEVELS, selected_menu_index, game_state
    stop_music()
    GAME_LEVELS['3'] = True
    game_state = STATE_MENU
    current_level_inner_state = STATE_GAMEPLAY
    selected_menu_index = menu_options_actions.index('3') 
    
    

# --- MAIN GAME LOOP ---
running = True
show_full_map = False 

while running:
    
    dt = clock.get_time() / 1000.0 
    keys = pygame.key.get_pressed() 
    
    # --- EVENT HANDLING ---
    for e in pygame.event.get():
        if e.type == pygame.QUIT or (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE):
            stop_music(); running = False
        
        # --- KEYDOWN HANDLING (for special keys like ENTER, BACKSPACE, and menu navigation) ---
        if e.type == pygame.KEYDOWN:
            # MENU INPUT
            if game_state == STATE_MENU:
                if e.key == pygame.K_UP: selected_menu_index = (selected_menu_index - 1) % len(main_menu_options)
                elif e.key == pygame.K_DOWN: selected_menu_index = (selected_menu_index + 1) % len(main_menu_options)
                elif e.key == pygame.K_RETURN: 
                    action = menu_options_actions[selected_menu_index]
                    if isinstance(action, str): # A level ID
                        load_level(action)
                    elif action == STATE_SETTINGS:
                        game_state = STATE_SETTINGS
                        selected_menu_index = 3 # Point selection to the FPS option (index 3 in main_menu_options)
                    elif action == STATE_SECRET_INPUT:
                        game_state = STATE_SECRET_INPUT
                        input_text = ""
                        pygame.mouse.set_visible(True)
            
            # SETTINGS INPUT
            elif game_state == STATE_SETTINGS:
                # Relative index: 0 is FPS, 1 is Back
                relative_index = selected_menu_index - 3 
                
                if e.key == pygame.K_UP or e.key == pygame.K_DOWN:
                    relative_index = (relative_index + (1 if e.key == pygame.K_DOWN else -1)) % 2
                    selected_menu_index = 3 + relative_index
                    
                elif e.key == pygame.K_LEFT and relative_index == 0: # Change FPS
                    current_fps_index = (current_fps_index - 1) % len(FPS_OPTIONS)
                    FPS = FPS_OPTIONS[current_fps_index]
                    current_message = f"FPS set to {FPS}"
                    message_timer = pygame.time.get_ticks() + 1500
                    
                elif e.key == pygame.K_RIGHT and relative_index == 0: # Change FPS
                    current_fps_index = (current_fps_index + 1) % len(FPS_OPTIONS)
                    FPS = FPS_OPTIONS[current_fps_index]
                    current_message = f"FPS set to {FPS}"
                    message_timer = pygame.time.get_ticks() + 1500

                elif e.key == pygame.K_RETURN:
                    if relative_index == 1: # Back
                        game_state = STATE_MENU
                        selected_menu_index = 0 
                elif e.key == pygame.K_ESCAPE:
                    game_state = STATE_MENU
                    selected_menu_index = 0
            
            # SECRET INPUT (Special keys: Enter, Backspace, Escape)
            elif game_state == STATE_SECRET_INPUT:
                if e.key == pygame.K_RETURN:
                    if input_text.strip().lower() == "destroy game":
                        GAME_LEVELS['1'] = True; GAME_LEVELS['2'] = True; GAME_LEVELS['3'] = True
                        game_state = STATE_MENU
                        current_message = "ACCESS GRANTED. All levels unlocked."
                        message_timer = pygame.time.get_ticks() + 4000
                    else:
                        current_message = "ACCESS DENIED. Incorrect code."
                        message_timer = pygame.time.get_ticks() + 2000
                        input_text = ""
                elif e.key == pygame.K_BACKSPACE: input_text = input_text[:-1]
                elif e.key == pygame.K_ESCAPE: game_state = STATE_MENU
            
            # L1 GAME INPUT (Special keys: Enter, Backspace, Escape, E, P)
            elif current_level_id == '1' and game_state == STATE_GAMEPLAY:
                if current_level_inner_state == STATE_GAMEPLAY:
                    if e.key == pygame.K_p and HAS_MAP: show_full_map = not show_full_map 
                    if e.key == pygame.K_e:
                        dx_map = px - MAP_X; dy_map = py - MAP_Y; dist_map = math.sqrt(dx_map**2 + dy_map**2)
                        if dist_map < MAP_PICKUP_DISTANCE and not HAS_MAP: 
                            HAS_MAP = True; SPRITES = [s for s in SPRITES if s[3] != MAP_TYPE]; current_message = "Map Retrieved. Press P to view."
                            message_timer = pygame.time.get_ticks() + 3000
                        dx_term = px - TERMINAL_X; dy_term = py - TERMINAL_Y; dist_term = math.sqrt(dx_term**2 + dy_term**2)
                        if dist_term < 1.0 and HAS_MAP: 
                            current_level_inner_state = STATE_TERMINAL_INPUT; pygame.mouse.set_visible(True); input_text = ""
                elif current_level_inner_state == STATE_TERMINAL_INPUT:
                    if e.key == pygame.K_RETURN:
                        if input_text.strip().lower() == TERMINAL_COMMAND: start_spin_ending()
                        else: 
                            current_message = "ERROR: Command not recognized. Try again."
                            message_timer = pygame.time.get_ticks() + 2000
                            input_text = "" 
                    elif e.key == pygame.K_BACKSPACE: input_text = input_text[:-1]
                    elif e.key == pygame.K_ESCAPE: game_state = STATE_MENU
            
            # L2 GAME INPUT
            elif current_level_id == '2' and game_state == STATE_GAMEPLAY:
                 if current_level_inner_state == STATE_GAMEOVER and e.key == pygame.K_r: load_level('2')
                 if current_level_inner_state == STATE_WIN and e.key == pygame.K_SPACE: game_state = STATE_MENU
                 if current_level_inner_state == STATE_GAMEPLAY:
                    if e.key == pygame.K_p and HAS_MAP: show_full_map = not show_full_map 
                    if e.key == pygame.K_f:
                        FLASHLIGHT_ON = not FLASHLIGHT_ON; NIGHT_VISION_ON = False
                    if e.key == pygame.K_g and not FLASHLIGHT_ON and STAMINA > 0:
                        NIGHT_VISION_ON = not NIGHT_VISION_ON
                    if e.key == pygame.K_e:
                        key_card = next((s for s in SPRITES if s[3] == KEY_CARD_TYPE), None)
                        if key_card:
                            kcx, kcy, _, _ = key_card
                            dist_to_card = math.sqrt((px - kcx)**2 + (py - kcy)**2)
                            if dist_to_card < KEY_CARD_PICKUP_DISTANCE and not ENDING_SEQUENCE_ACTIVE_L2:
                                SPRITES = [s for s in SPRITES if s[3] != KEY_CARD_TYPE]
                                handle_level_2_completion()

            # L3 INPUT
            elif current_level_id == '3' and game_state == STATE_GAMEPLAY:
                 if e.key == pygame.K_p: show_full_map = not show_full_map
                 if e.key == pygame.K_e and current_level_inner_state == STATE_GAMEPLAY:
                     # Car Check (for enter/exit)
                     car_sprite = next((s for s in SPRITES if s[3] == "car"), None)
                     if car_sprite:
                         cx, cy, _, _ = car_sprite
                         dist_to_car = math.sqrt((px - cx)**2 + (py - cy)**2)
                         if dist_to_car < 1.0:
                             IN_CAR = not IN_CAR
                             current_message = "IN CAR: Movement is faster, and you can CRASH through destructible walls ('D' on map). Press E to exit." if IN_CAR else "OUT OF CAR. Back to walking speed."
                             message_timer = pygame.time.get_ticks() + 4000
                             if IN_CAR: px, py = cx, cy # Snap to car position
                             
                     # Terminal Check (for space shooter start)
                     terminal_sprite = next((s for s in SPRITES if s[3] == "shooter_terminal"), None)
                     if terminal_sprite:
                         tx, ty, _, _ = terminal_sprite
                         dist_to_terminal = math.sqrt((px - tx)**2 + (py - ty)**2)
                         if dist_to_terminal < 1.0:
                             transition_to_space_shooter()
            
            # WIN STATE INPUT
            elif game_state == STATE_WIN and e.key == pygame.K_SPACE:
                 game_state = STATE_MENU
                 selected_menu_index = 0
        
        # --- TEXTINPUT HANDLING (for character input only - NO special keys here) ---
        elif e.type == pygame.TEXTINPUT:
            is_l1_terminal = current_level_id == '1' and current_level_inner_state == STATE_TERMINAL_INPUT
            is_secret_input = game_state == STATE_SECRET_INPUT
            
            # This is where the problematic line was. It is now safely inside TEXTINPUT check.
            if (is_l1_terminal or is_secret_input) and len(input_text) < 50:
                input_text += e.unicode

    
    # --- STATE RENDERING & LOGIC ---
    
    if game_state == STATE_MENU:
        draw_main_menu()
    
    elif game_state == STATE_SETTINGS:
        draw_settings_menu()
        draw_message() # Draw message for FPS change feedback
    
    elif game_state == STATE_SECRET_INPUT:
        draw_secret_input()
        draw_message()

    elif game_state == STATE_SPACE_SHOOTER:
        update_space_shooter(dt)
        draw_space_shooter()

    elif game_state == STATE_GAMEPLAY:
        
        center_y = HEIGHT // 2
        current_FOV = FOV
        
        # 1. BACKGROUND DRAWING (Level-specific)
        if current_level_id == '1' or current_level_id == '2':
            if current_level_inner_state not in [STATE_SPIN_ENDING, STATE_GAMEOVER, STATE_WIN]:
                screen.fill(DARK_CEILING)
                pygame.draw.rect(screen, DARK_FLOOR, (0, center_y, WIDTH, HEIGHT - center_y))
        elif current_level_id == '3':
            draw_level_3_scene()

        # 2. LEVEL-SPECIFIC LOGIC
        if current_level_id == '2' and current_level_inner_state == STATE_GAMEPLAY:
            is_moving = keys[pygame.K_w] or keys[pygame.K_s] or keys[pygame.K_a] or keys[pygame.K_d]
            update_stamina(dt, keys, is_moving)
            update_monster_ai(dt)


        # 3. WALL RAYCASTING (Shared for L1, L2, L3 walls)
        if current_level_inner_state not in [STATE_TERMINAL_INPUT, STATE_SPIN_ENDING, STATE_GAMEOVER, STATE_WIN]:
            for i in range(RAY_COUNT): Z_BUFFER[i] = float('inf') 

            for ray_idx in range(RAY_COUNT): 
                ray_angle = angle - current_FOV / 2 + ray_idx * (current_FOV / RAY_COUNT)
                distance, color, texture_id, hit_x, hit_y = cast_ray_dda(ray_angle) 
                
                correct_dist = distance * math.cos(ray_angle - angle)
                Z_BUFFER[ray_idx] = distance
                
                max_ray_dist = MAX_VISIBILITY_DISTANCE * (1.5 if current_level_id == '3' else 1.0)
                if distance < max_ray_dist: 
                    wall_height = WALL_SCALE / (correct_dist + 1e-6) 
                    top = center_y - wall_height // 2 
                    
                    final_shading = calculate_shading(distance, ray_angle, hit_x, hit_y)
                    R, G, B = color
                    R = int(min(255, max(0, R * (1 - final_shading)))); G = int(min(255, max(0, G * (1 - final_shading))))
                    B = int(min(255, max(0, B * (1 - final_shading)))); final_wall_color = (R, G, B)
                    
                    draw_x = ray_idx * RAY_STEP_SIZE
                    pygame.draw.rect(screen, final_wall_color, (draw_x, top, RAY_STEP_SIZE + 1, wall_height))
        
            draw_sprites() # Draw sprites over walls

        # 4. LEVEL-SPECIFIC RENDERING/OVERLAYS
        if current_level_id == '1':
            if current_level_inner_state == STATE_TERMINAL_INPUT:
                draw_terminal_input()
            elif current_level_inner_state == STATE_SPIN_ENDING:
                draw_seamless_ending() 
            elif HAS_MAP:
                draw_map(show_full_map)
                
        elif current_level_id == '2':
            if current_level_inner_state == STATE_GAMEOVER:
                draw_game_over()
            elif current_level_inner_state == STATE_WIN:
                pass 
            else: # STATE_GAMEPLAY / L2 Ending sequence
                draw_stamina_bar()
                if HAS_MAP: draw_map(show_full_map) # Map is drawn if HAS_MAP is true
                if ENDING_SEQUENCE_ACTIVE_L2:
                    t = (pygame.time.get_ticks() - (ENDING_SEQUENCE_TIMER_L2 - 4000)) / 4000
                    
                    # Assuming basic runner logic is handled elsewhere or is simple graphic
                    RUNNER_POS_X = RUNNER_START_X + (RUNNER_END_X - RUNNER_START_X) * min(1.0, t)
                    
                    pygame.draw.rect(screen, GREEN, (RUNNER_POS_X, RUNNER_POS_Y, 20, 50)) 
                    
                    if pygame.time.get_ticks() > ENDING_SEQUENCE_TIMER_L2:
                        handle_level_2_end_screen()

        elif current_level_id == '3':
            draw_map(show_full_map)
            # Car Status Overlay
            car_status_text = "Status: IN CAR (Crash Ready)" if IN_CAR else "Status: ON FOOT (Find Car 'E')"
            render_line(screen, coord_font, car_status_text, (WIDTH - 250, 10), YELLOW if IN_CAR else WHITE)


        # 5. MOVEMENT (Shared for all levels in STATE_GAMEPLAY)
        if current_level_inner_state == STATE_GAMEPLAY:
            pygame.mouse.set_visible(False)
            if keys[pygame.K_LEFT]: angle -= 0.05
            if keys[pygame.K_RIGHT]: angle += 0.05
            
            move_dir = 0; strafe_dir = 0
            if keys[pygame.K_w]: move_dir = 1
            if keys[pygame.K_s]: move_dir = -1
            if keys[pygame.K_a]: strafe_dir = -1
            if keys[pygame.K_d]: strafe_dir = 1
            
            # Use standard movement speed, or CAR_SPEED_MULTIPLIER if in the car
            movement_speed_factor = CAR_SPEED_MULTIPLIER if (current_level_id == '3' and IN_CAR) else 1.0
            current_speed = PLAYER_SPEED * dt * 150 * movement_speed_factor
            
            if move_dir != 0:
                dx = math.cos(angle) * current_speed * move_dir; dy = math.sin(angle) * current_speed * move_dir
                new_px = px + dx; new_py = py + dy
                # check_wall handles the destructible wall logic
                if not check_wall(new_px, py, PLAYER_RADIUS): px = new_px 
                if not check_wall(px, new_py, PLAYER_RADIUS): py = new_py 
            if strafe_dir != 0:
                strafe_angle = angle + math.pi / 2 
                dx = math.cos(strafe_angle) * current_speed * strafe_dir; dy = math.sin(strafe_angle) * current_speed * strafe_dir
                new_px = px + dx; new_py = py + dy
                if not check_wall(new_px, py, PLAYER_RADIUS): px = new_px 
                if not check_wall(px, new_py, PLAYER_RADIUS): py = new_py 
                
            # If in car, move the car sprite as well
            if current_level_id == '3' and IN_CAR:
                new_sprites = []
                for s_idx, (sx, sy, img, type_id) in enumerate(SPRITES):
                    if type_id == "car":
                        new_sprites.append((px, py, img, type_id))
                    else:
                        new_sprites.append((sx, sy, img, type_id))
                SPRITES = new_sprites
                
        draw_message()

    elif game_state == STATE_WIN:
        screen.fill(BLACK)
        if current_level_id == 'space_shooter_win':
            win_text = "SPACE ESCAPE SUCCESSFUL: WELCOME BACK"
            message_text = "Press SPACE to return to Menu and proceed."
            win_color = BLUE
            GAME_LEVELS['3'] = True # Ensure L3 is unlocked for return, if needed
        else: # L2 win
            win_text = "MISSION COMPLETE"
            message_text = "Press SPACE to return to Menu"
            win_color = GREEN
            
        render_line(screen, font_large, win_text, 
                    (WIDTH // 2 - font_large.size(win_text)[0] // 2, HEIGHT // 3), win_color)
        render_line(screen, font_small, message_text, 
                    (WIDTH // 2 - font_small.size(message_text)[0] // 2, HEIGHT // 3 + 100), WHITE)


    clock.tick(FPS) # Use the global FPS variable
    pygame.display.flip()

pygame.quit()
