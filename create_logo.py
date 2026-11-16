from PIL import Image, ImageDraw, ImageFont
import math

def create_nt_logo():
    size = 512
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # 1. Desenha o Escudo Estilizado (Shield)
    points = [
        (256, 30),   # Topo centro
        (440, 100),  # Topo direita
        (440, 270),  # Meio direita
        (256, 470),  # Ponta inferior
        (72, 270),   # Meio esquerda
        (72, 100),   # Topo esquerda
    ]

    # Gradiente vertical simulado para o escudo exterior (Brave Orange / Burgundy)
    # Cores: Laranja vibrante (#ff5500) para bordô (#800020)
    for i in range(len(points)):
        pass

    # Desenha a sombra suave
    shadow_points = [(p[0] + 4, p[1] + 8) for p in points]
    draw.polygon(shadow_points, fill=(15, 5, 8, 140))

    # Borda externa com gradiente de laranja para carmesim
    draw.polygon(points, fill=(255, 85, 0, 255))

    # Escudo interno menor (fundo escuro luxuoso com gradiente vinho)
    inner_points = [
        (256, 52),
        (418, 115),
        (418, 260),
        (256, 442),
        (94, 260),
        (94, 115),
    ]
    draw.polygon(inner_points, fill=(30, 8, 15, 255))

    # Detalhe de linha de brilho neon interna
    accent_points = [
        (256, 75),
        (396, 130),
        (396, 250),
        (256, 415),
        (116, 250),
        (116, 130),
    ]
    draw.line(accent_points + [(256, 75)], fill=(255, 95, 30, 180), width=3)

    # 2. Desenha o texto "NT" moderno e imponente no centro
    # Letra N (2 hastes verticais e 1 diagonal estilizada)
    n_color = (255, 255, 255, 255)
    orange_accent = (255, 106, 0, 255)

    # Haste esquerda do N
    draw.rounded_rectangle([150, 165, 182, 335], radius=6, fill=n_color)
    # Diagonal do N
    draw.polygon([
        (182, 165),
        (242, 335),
        (220, 335),
        (160, 165)
    ], fill=orange_accent)
    # Haste direita do N
    draw.rounded_rectangle([220, 165, 252, 335], radius=6, fill=n_color)

    # Letra T (Barra horizontal e barra vertical)
    # Barra horizontal do T
    draw.rounded_rectangle([270, 165, 375, 197], radius=6, fill=orange_accent)
    # Barra vertical do T
    draw.rounded_rectangle([306, 197, 338, 335], radius=6, fill=n_color)

    # Salva em tamanhos padrão
    img_256 = img.resize((256, 256), Image.Resampling.LANCZOS)
    img_128 = img.resize((128, 128), Image.Resampling.LANCZOS)
    img_64 = img.resize((64, 64), Image.Resampling.LANCZOS)
    img_32 = img.resize((32, 32), Image.Resampling.LANCZOS)
    img_16 = img.resize((16, 16), Image.Resampling.LANCZOS)

    img.save("logo.png")
    img_256.save("logo_256.png")
    
    # Salva arquivo .ico completo com múltiplos tamanhos para o Windows
    img.save("logo.ico", format="ICO", sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)])
    print("Logo NT-Browser gerado com sucesso!")

if __name__ == "__main__":
    create_nt_logo()
