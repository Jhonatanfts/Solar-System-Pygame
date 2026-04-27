import pygame
import math
import sys

# Inicialização
pygame.init()

# Constantes da tela
WIDTH, HEIGHT = 1000, 700
CENTER = (WIDTH // 2, HEIGHT // 2)
FPS = 60

# Cores
PRETO = (0, 0, 0)
BRANCO = (255, 255, 255)
AMARELO = (255, 255, 0)
AZUL = (100, 149, 237)
VERMELHO = (255, 99, 71)
CINZA = (200, 200, 200)
VERDE = (0, 255, 0)

# Configuração da tela
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Simulador do Sistema Solar 2D")
clock = pygame.time.Clock()

# ==================== MATRIZES HOMOGÊNEAS 3x3 ====================
def matriz_translacao(tx, ty):
    return [[1, 0, tx],
            [0, 1, ty],
            [0, 0, 1]]

def matriz_rotacao(ang_rad):
    cos = math.cos(ang_rad)
    sen = math.sin(ang_rad)
    return [[cos, -sen, 0],
            [sen,  cos, 0],
            [0,    0,   1]]

def matriz_escala(sx, sy):
    return [[sx, 0, 0],
            [0, sy, 0],
            [0, 0, 1]]

def multiplicar_matriz_vetor(mat, vetor):
    # vetor é [x, y, 1]
    x, y, w = vetor
    novo_x = mat[0][0]*x + mat[0][1]*y + mat[0][2]*w
    novo_y = mat[1][0]*x + mat[1][1]*y + mat[1][2]*w
    novo_w = mat[2][0]*x + mat[2][1]*y + mat[2][2]*w
    if novo_w != 0:
        novo_x /= novo_w
        novo_y /= novo_w
    return (novo_x, novo_y)

# ==================== DADOS DOS PLANETAS ====================
# (nome, raio_orbita, raio_visivel, velocidade_angular (rad/simulado), cor)
planetas = [
    ("Mercúrio", 80,  6, 0.04, (200, 200, 200)),
    ("Vênus",   120, 8, 0.025, (255, 200, 100)),
    ("Terra",   170, 9, 0.02, AZUL),
    ("Marte",   220, 7, 0.017, VERMELHO),
    ("Júpiter", 300, 14, 0.009, (200, 180, 150)),
    ("Saturno", 380, 12, 0.007, (220, 200, 120)),
    ("Urano",   450, 10, 0.005, (150, 200, 220)),
    ("Netuno",  520, 10, 0.004, (70, 130, 200))
]

# Posições angulares iniciais (radianos)
angulos = [0.0] * len(planetas)

# ==================== CONTROLE DE TEMPO ====================
tempo_simulado = 0.0       # em "dias" (unidade arbitrária)
velocidade_tempo = 1.0     # multiplicador
pausado = False

# Fator de zoom (extra)
zoom = 1.0
# Posição da câmera (para arrastar - extra)
camera_x, camera_y = 0, 0
arrastando = False
mouse_inicio = (0, 0)

# ==================== FUNÇÕES ====================
def aplicar_camera(ponto):
    """Aplica zoom e translação da câmera a um ponto (x, y)"""
    x, y = ponto
    # Primeiro escala (zoom) em torno da origem (0,0) que é o centro da tela?
    # Na prática, queremos zoom em relação ao centro da tela.
    # Vamos usar uma matriz de escala global e depois translação.
    # Para simplificar, aplicamos zoom primeiro e depois transladamos.
    x_zoom = x * zoom
    y_zoom = y * zoom
    # Translação da câmera (movimento)
    x_final = x_zoom + camera_x
    y_final = y_zoom + camera_y
    return (x_final, y_final)

def desenhar_orbita(centro, raio):
    """Desenha a órbita como um círculo guia, já aplicando câmera"""
    # Como o centro e o raio são afetados pela câmera, precisamos transformar pontos
    pontos = []
    for ang in range(0, 360, 10):
        rad = math.radians(ang)
        x = centro[0] + raio * math.cos(rad)
        y = centro[1] + raio * math.sin(rad)
        px, py = aplicar_camera((x, y))
        pontos.append((px, py))
    if len(pontos) > 1:
        pygame.draw.lines(screen, CINZA, False, pontos, 1)

def desenhar_planeta(pos, raio, cor):
    """Desenha o planeta na tela após aplicar câmera"""
    px, py = aplicar_camera(pos)
    # O raio também deve ser escalado pelo zoom
    raio_zoom = raio * zoom
    pygame.draw.circle(screen, cor, (int(px), int(py)), max(1, int(raio_zoom)))

def atualizar_posicoes(dt):
    global angulos
    if pausado:
        return
    # dt em segundos, mas vamos usar uma unidade fixa: cada frame com velocidade normal
    # Usaremos o multiplicador velocidade_tempo
    incremento = velocidade_tempo * 0.01  # sensibilidade ajustável
    for i in range(len(planetas)):
        angulos[i] += planetas[i][3] * incremento
        if angulos[i] > 2*math.pi:
            angulos[i] -= 2*math.pi

def verificar_alinhamento():
    """Verifica se todos os planetas estão aproximadamente alinhados (mesmo ângulo)"""
    # Alinhamento aproximado: diferença angular máxima entre planetas < 0.1 rad
    if len(angulos) == 0:
        return False
    max_ang = max(angulos)
    min_ang = min(angulos)
    # Considerar a volta circular: se a diferença for > pi, usar complemento
    diff = max_ang - min_ang
    if diff > math.pi:
        diff = 2*math.pi - diff
    return diff < 0.1  # tolerância

# ==================== LOOP PRINCIPAL ====================
def main():
    global tempo_simulado, velocidade_tempo, pausado, zoom, camera_x, camera_y, arrastando, mouse_inicio
    fonte = pygame.font.Font(None, 36)
    ultimo_alinhamento = False
    mostrar_mensagem_alinhamento = 0  # contador de frames para exibir msg

    running = True
    while running:
        dt = clock.tick(FPS) / 1000.0  # segundos desde último frame

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            # Controles de teclado
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_UP:
                    velocidade_tempo += 0.5
                elif event.key == pygame.K_DOWN:
                    velocidade_tempo = max(0.1, velocidade_tempo - 0.5)
                elif event.key == pygame.K_SPACE:
                    pausado = not pausado
                # Zoom extra
                elif event.key == pygame.K_PLUS or event.key == pygame.K_EQUALS:
                    zoom = min(3.0, zoom + 0.1)
                elif event.key == pygame.K_MINUS:
                    zoom = max(0.3, zoom - 0.1)
                # Resetar zoom e câmera
                elif event.key == pygame.K_r:
                    zoom = 1.0
                    camera_x, camera_y = 0, 0

            # Controle de câmera com mouse (arrastar)
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:  # botão esquerdo
                    arrastando = True
                    mouse_inicio = event.pos
            elif event.type == pygame.MOUSEBUTTONUP:
                if event.button == 1:
                    arrastando = False
            elif event.type == pygame.MOUSEMOTION:
                if arrastando:
                    dx = event.pos[0] - mouse_inicio[0]
                    dy = event.pos[1] - mouse_inicio[1]
                    camera_x += dx
                    camera_y += dy
                    mouse_inicio = event.pos

        # Atualizar tempo simulado
        if not pausado:
            tempo_simulado += velocidade_tempo * dt * 10  # fator para dias

        # Atualizar ângulos dos planetas
        atualizar_posicoes(dt)

        # Verificar alinhamento
        alinhado = verificar_alinhamento()
        if alinhado and not ultimo_alinhamento:
            mostrar_mensagem_alinhamento = 120  # exibir por 2 segundos (120 frames a 60 FPS)
        ultimo_alinhamento = alinhado
        if mostrar_mensagem_alinhamento > 0:
            mostrar_mensagem_alinhamento -= 1

        # Desenhar
        screen.fill(PRETO)

        # --- Desenhar órbitas (guias) ---
        # As órbitas são círculos centrados no sol (CENTER)
        for p in planetas:
            raio_orb = p[1]
            desenhar_orbita(CENTER, raio_orb)

        # --- Desenhar Sol (fixo no centro, mas sujeito a câmera) ---
        sol_pos = aplicar_camera(CENTER)
        raio_sol = 20 * zoom
        pygame.draw.circle(screen, AMARELO, (int(sol_pos[0]), int(sol_pos[1])), max(1, int(raio_sol)))

        # --- Desenhar Planetas ---
        for i, p in enumerate(planetas):
            nome, raio_orb, raio_vis, vel_ang, cor = p
            ang = angulos[i]
            # Posição orbital (sem câmera ainda)
            x = CENTER[0] + raio_orb * math.cos(ang)
            y = CENTER[1] + raio_orb * math.sin(ang)
            desenhar_planeta((x, y), raio_vis, cor)

        # --- Interface (textos) ---
        # Contador de tempo
        anos = int(tempo_simulado // 365)
        dias = int(tempo_simulado % 365)
        texto_tempo = fonte.render(f"Tempo: {anos} anos, {dias} dias", True, BRANCO)
        screen.blit(texto_tempo, (10, 10))

        # Velocidade
        texto_vel = fonte.render(f"Velocidade: {velocidade_tempo:.1f}x", True, BRANCO)
        screen.blit(texto_vel, (10, 50))

        if pausado:
            texto_pause = fonte.render("PAUSADO (ESPACO)", True, BRANCO)
            screen.blit(texto_pause, (10, 90))

        # Mensagem de alinhamento
        if mostrar_mensagem_alinhamento > 0:
            texto_align = fonte.render("ALINHAMENTO PLANETÁRIO!", True, VERDE)
            # centralizar
            rect = texto_align.get_rect(center=(WIDTH//2, 100))
            screen.blit(texto_align, rect)

        # Instruções
        fonte_peq = pygame.font.Font(None, 24)
        instrucoes = [
            "↑/↓ : acelerar/desacelerar tempo",
            "ESPACO : pausar",
            "+/- : zoom",
            "Mouse arrastar : mover câmera",
            "R : resetar zoom/câmera"
        ]
        for i, linha in enumerate(instrucoes):
            txt = fonte_peq.render(linha, True, CINZA)
            screen.blit(txt, (10, HEIGHT - 100 + i*20))

        pygame.display.flip()
        clock.tick(FPS)

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()
# Exemplo: posição inicial do planeta em (raio_orb, 0)
ponto = (raio_orb, 0)
mat_rot = matriz_rotacao(angulo)
pos_rot = multiplicar_matriz_vetor(mat_rot, [ponto[0], ponto[1], 1])
x = CENTER[0] + pos_rot[0]
y = CENTER[1] + pos_rot[1]
