import cv2
import os
import time
import config  # Importando as configurações (incluindo URL e Diretórios)

# --- Configuração ---

# 1. Defina o diretório para salvar os rostos (Vindo do config.py)
DIRETORIO_SAIDA = config.FACE_IMAGES_DIR

if not os.path.exists(DIRETORIO_SAIDA):
    os.makedirs(DIRETORIO_SAIDA)
    print(f"Diretório '{DIRETORIO_SAIDA}' criado.")

# 2. Carregue o classificador de faces (modelo pré-treinado do OpenCV)
caminho_cascade = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
face_cascade = cv2.CascadeClassifier(caminho_cascade)

# 3. Conecte-se à câmera
# Usando a variável importada do arquivo config.py
FONTE_VIDEO = config.CAMERA_RTSP_URL

cap = cv2.VideoCapture(FONTE_VIDEO)

# Verificação crucial
if not cap.isOpened():
    print(f"Erro: Não foi possível abrir a fonte de vídeo.")
    print(f"Verifique a URL RTSP no config.py: {FONTE_VIDEO}")
    print("O IP está correto? A senha mudou? O PC tem acesso à rede da câmera?")
    exit()

print(f"Conectado ao stream: {FONTE_VIDEO}")
print(f"Salvando imagens em: {DIRETORIO_SAIDA}")
print("Iniciando captura... Pressione 'q' para sair.")
contador = 0

# --- Loop Principal ---

while True:
    # 1. Ler um frame do vídeo
    ret, frame = cap.read()
    if not ret:
        print("Stream perdido ou finalizado.")
        # Tentar reconectar pode ser uma opção aqui, mas por enquanto, só saímos
        break

    # 2. Converter para escala de cinza (mais rápido para o Haar Cascade)
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

    # 3. Detectar faces
    faces = face_cascade.detectMultiScale(
        gray, scaleFactor=1.1, minNeighbors=5, minSize=(30, 30))

    # 4. Iterar sobre cada rosto encontrado
    for (x, y, w, h) in faces:
        # 5. Recortar o rosto do frame original (colorido)
        rosto_recortado = frame[y:y+h, x:x+w]

        # 6. Salvar a imagem do rosto
        # Usamos um timestamp para garantir nome único
        nome_arquivo = f"rosto_{int(time.time() * 1000)}_{contador}.jpg"
        caminho_completo = os.path.join(DIRETORIO_SAIDA, nome_arquivo)

        cv2.imwrite(caminho_completo, rosto_recortado)
        contador += 1

        # Opcional: Desenhar um retângulo na tela (visualização)
        cv2.rectangle(frame, (x, y), (x+w, y+h), (0, 255, 0), 2)

    # Opcional: Mostrar o vídeo ao vivo com as detecções
    # Isso pode consumir bastante processamento e atrasar a captura.
    # Comente a linha abaixo se o script precisar rodar "cego" (headless).
    # cv2.imshow('Video - Deteccao de Faces', frame)

    # Condição de saída (pressionar 'q')
    # O waitKey é necessário mesmo se não mostrarmos a janela, para processar eventos
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

# --- Limpeza ---
print(f"Encerrando captura. Total de {contador} rostos salvos.")
cap.release()
cv2.destroyAllWindows()
