import pygame
import random
import math
import sys

# ── Parameter ──────────────────────────────────────────────────────────────────
FIELD_SIZE    = 800   # Seitenlänge des Felds in Pixel
NUM_POINTS    = 1000   # Anzahl der Punkte
INFECT_DIST   = 10    # Ansteckungsradius in Pixel
RECOVER_STEPS = 300   # Schritte bis Rot → Blau (0 = nie)
PC_INFECTED_START = 0.05  # Anteil infizierter Punkte zu Beginn (0.05 = 5 %)

# ── Konstanten ─────────────────────────────────────────────────────────────────
FPS          = 500
POINT_RADIUS = 5
SPEED        = 1.3
CHART_WIDTH  = 300   # Breite des Chart-Panels rechts

BLUE = (70, 130, 220)   # Susceptible
RED  = (220, 50,  50)   # Infected
GRAY = (140, 140, 140)  # Recovered

# ── Punkt-Klasse ───────────────────────────────────────────────────────────────
class Point:
    def __init__(self, x, y, infected=False):
        self.x = float(x)
        self.y = float(y)
        angle = random.uniform(0, 2 * math.pi)
        self.vx = math.cos(angle) * SPEED
        self.vy = math.sin(angle) * SPEED
        self.infected = infected
        self.recovered = False
        self.recover_timer = 0  # Schritte seit Infektion

    # Zufällige Richtungsänderung (winkelbasierter Random-Walk)
    def _jitter(self):
        angle = math.atan2(self.vy, self.vx)
        angle += random.uniform(-0.15, 0.15)  # max ~8.6° Drehung pro Schritt
        self.vx = math.cos(angle) * SPEED
        self.vy = math.sin(angle) * SPEED

    def update(self):
        self._jitter()
        self.x += self.vx
        self.y += self.vy

        # Wände abprallen
        if self.x < POINT_RADIUS:
            self.x = POINT_RADIUS
            self.vx = abs(self.vx)
        elif self.x > FIELD_SIZE - POINT_RADIUS:
            self.x = FIELD_SIZE - POINT_RADIUS
            self.vx = -abs(self.vx)

        if self.y < POINT_RADIUS:
            self.y = POINT_RADIUS
            self.vy = abs(self.vy)
        elif self.y > FIELD_SIZE - POINT_RADIUS:
            self.y = FIELD_SIZE - POINT_RADIUS
            self.vy = -abs(self.vy)

        # Erholung
        if self.infected:
            self.recover_timer += 1
            if RECOVER_STEPS > 0 and self.recover_timer >= RECOVER_STEPS:
                self.infected = False
                self.recovered = True
                self.recover_timer = 0

    def infect(self):
        # Genesene (R) sind immun
        if not self.infected and not self.recovered:
            self.infected = True
            self.recover_timer = 0

    @property
    def color(self):
        if self.infected:
            return RED
        if self.recovered:
            return GRAY
        return BLUE

    def draw(self, surface):
        pygame.draw.circle(surface, self.color, (int(self.x), int(self.y)), POINT_RADIUS)

# ── Initialisierung ────────────────────────────────────────────────────────────
pygame.init()
screen = pygame.display.set_mode((FIELD_SIZE + CHART_WIDTH, FIELD_SIZE))
pygame.display.set_caption("SIR-ähnliche Simulation")
clock = pygame.time.Clock()
font  = pygame.font.SysFont("monospace", 16)

# Verlaufs-History
history_infected    = []
history_susceptible = []
history_recovered   = []


def draw_chart(surface, hist_inf, hist_sus, hist_rec, x0, y0, w, h):
    """Zeichnet den zeitlichen Verlauf als Liniendiagramm."""
    # Hintergrund
    pygame.draw.rect(surface, (30, 30, 30), (x0, y0, w, h))
    pygame.draw.rect(surface, (60, 60, 60), (x0, y0, w, h), 1)

    pad   = 30
    gx    = x0 + pad
    gy    = y0 + pad
    gw    = w - pad - 8
    gh    = h - pad * 2

    # Achsen
    pygame.draw.line(surface, (120, 120, 120), (gx, gy), (gx, gy + gh))
    pygame.draw.line(surface, (120, 120, 120), (gx, gy + gh), (gx + gw, gy + gh))

    n = len(hist_inf)
    if n < 2:
        return

    max_val = NUM_POINTS if NUM_POINTS > 0 else 1

    def to_px(idx, val):
        px = gx + int(idx / (n - 1) * gw)
        py = gy + gh - int(val / max_val * gh)
        return px, py

    # Linien: S blau, I rot, R grau
    for series, color in ((hist_sus, BLUE), (hist_inf, RED), (hist_rec, GRAY)):
        pts = [to_px(i, v) for i, v in enumerate(series)]
        pygame.draw.lines(surface, color, False, pts, 2)

    # Y-Achsenbeschriftung
    for label, val in ((str(NUM_POINTS), NUM_POINTS), ("0", 0)):
        _, py = to_px(0, val)
        lbl = font.render(label, True, (160, 160, 160))
        surface.blit(lbl, (x0 + 2, py - 8))

    # Legende
    for i, (label, color) in enumerate((("S gesund", BLUE), ("I infiziert", RED), ("R genesen", GRAY))):
        pygame.draw.rect(surface, color, (x0 + pad, y0 + gh + pad + 4 + i * 18, 10, 10))
        lbl = font.render(label, True, color)
        surface.blit(lbl, (x0 + pad + 14, y0 + gh + pad + i * 18))

# Startpopulation: ~10 % infiziert
points = []
for _ in range(NUM_POINTS):
    x = random.randint(POINT_RADIUS, FIELD_SIZE - POINT_RADIUS)
    y = random.randint(POINT_RADIUS, FIELD_SIZE - POINT_RADIUS)
    infected = random.random() < PC_INFECTED_START if 'PC_INFECTED_START' in globals() else 0.1
    points.append(Point(x, y, infected))

# ── Hauptschleife ──────────────────────────────────────────────────────────────
running = True
step    = 0

while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            running = False

    # Bewegung
    for p in points:
        p.update()

    # Kollision + Infektion zwischen allen Punktpaaren
    diameter = POINT_RADIUS * 2
    for i in range(len(points)):
        for j in range(i + 1, len(points)):
            a, b = points[i], points[j]
            dx = a.x - b.x
            dy = a.y - b.y
            dist = math.sqrt(dx * dx + dy * dy)

            # Infektion
            if dist < INFECT_DIST:
                if a.infected and not b.infected:
                    b.infect()
                elif b.infected and not a.infected:
                    a.infect()

            # Elastischer Stoß bei Überlappung
            if dist < diameter and dist > 0:
                # Normalisierter Stoßvektor
                nx = dx / dist
                ny = dy / dist

                # Relativgeschwindigkeit entlang der Stoßnormalen
                dvx = a.vx - b.vx
                dvy = a.vy - b.vy
                dot = dvx * nx + dvy * ny

                # Nur stoßen wenn Punkte aufeinander zubewegen
                if dot < 0:
                    a.vx -= dot * nx
                    a.vy -= dot * ny
                    b.vx += dot * nx
                    b.vy += dot * ny

                    # Geschwindigkeit nach Stoß auf SPEED normieren
                    for p in (a, b):
                        spd = math.hypot(p.vx, p.vy)
                        if spd > 0:
                            p.vx = p.vx / spd * SPEED
                            p.vy = p.vy / spd * SPEED

                # Überlappung auflösen (Punkte auseinanderschieben)
                overlap = (diameter - dist) / 2
                a.x += nx * overlap
                a.y += ny * overlap
                b.x -= nx * overlap
                b.y -= ny * overlap

    step += 1

    # History aufzeichnen
    num_infected    = sum(1 for p in points if p.infected)
    num_recovered   = sum(1 for p in points if p.recovered)
    num_susceptible = NUM_POINTS - num_infected - num_recovered
    history_infected.append(num_infected)
    history_susceptible.append(num_susceptible)
    history_recovered.append(num_recovered)

    # ── Zeichnen ───────────────────────────────────────────────────────────────
    screen.fill((20, 20, 20))

    # Ansteckungsradius-Kreise um infizierte Punkte (schwach)
    for p in points:
        if p.infected:
            pygame.draw.circle(screen, (80, 20, 20), (int(p.x), int(p.y)), INFECT_DIST, 1)

    for p in points:
        p.draw(screen)

    # Chart
    draw_chart(screen, history_infected, history_susceptible, history_recovered,
               FIELD_SIZE, 0, CHART_WIDTH, FIELD_SIZE)

    # HUD
    hud_lines = [
        f"FPS:         {clock.get_fps():.1f}",
        f"Schritt:     {step}",
        f"Susceptible: {num_susceptible}",
        f"Infiziert:   {num_infected}",
        f"Genesen:     {num_recovered}",
        f"[ESC] Beenden",
    ]
    for i, line in enumerate(hud_lines):
        surf = font.render(line, True, (200, 200, 200))
        screen.blit(surf, (8, 8 + i * 20))

    pygame.display.flip()
    clock.tick(FPS)

pygame.quit()
sys.exit()
