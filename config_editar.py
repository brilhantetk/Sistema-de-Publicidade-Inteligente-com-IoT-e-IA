# ============================================================
# ARQUIVO DE CONFIGURAÇÃO CENTRALIZADA
# Projeto Final: Sistema de Publicidade Inteligente (IoT + IA)
# ============================================================

# ATENÇÃO!  RENOMEAR ESTE ARQUIVO PARA config.py

# --- 1. Configurações do Banco de Dados MySQL ---
# Dados de conexão com o banco de dados remoto
import os
DB_HOST = "[SERVIDOR]"
DB_PORT = 3306
DB_NAME = "[BASEDEDADOS]"
DB_USER = "[USUARIODEBANCO]"
DB_PASS = "[SENHADEBANCO]"

# --- 2. Configurações da Câmera (IoT) ---
# URL RTSP para conexão com a câmera Intelbras iME 360C
# Formato: rtsp://usuario:senha@ip:porta/caminho   (este formato pode ter variação pelo modelo de câmera)
CAMERA_RTSP_URL = 'rtsp://[USUARIO]:[SENHA]@[IP]:[PORTA]/cam/realmonitor?channel=1&subtype=0'

# --- 3. Configurações de Diretórios ---
# Pasta temporária onde o script 'capturar.py' salva os rostos
# e onde o worker de IA ('app.py') busca as imagens para análise.
FACE_IMAGES_DIR = 'imagens_rostos'

# Pasta onde as imagens de publicidade (H01.jpg, etc.) estão armazenadas.
ADS_IMAGES_DIR = 'imagens_publicidades'

# --- 4. Configurações de Segurança ---
# Chave secreta para sessões do Flask (Login)
# Em produção, use uma variável de ambiente.
SECRET_KEY = os.environ.get(
    'SECRET_KEY', 'chave_secreta_padrao_projeto_iot_ia_2025')
