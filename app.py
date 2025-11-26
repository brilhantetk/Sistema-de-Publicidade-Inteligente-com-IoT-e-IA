# --- 0. IMPORTAÇÕES ---
# Eu importo as bibliotecas necessárias para o servidor web (Flask),
# para a base de dados (mysql), para sorteios (random) e para o sistema (os).
from flask import (
    Flask, jsonify, render_template, send_from_directory, 
    request, redirect, url_for, flash, Response, make_response
)
# --- NOVAS IMPORTAÇÕES PARA LOGIN ---
from flask_login import (
    LoginManager, UserMixin, login_user, 
    logout_user, login_required, current_user
)
from werkzeug.security import check_password_hash, generate_password_hash
# --- FIM DAS NOVAS IMPORTAÇÕES ---

import mysql.connector
import config  # O nosso ficheiro de configurações
import random
from datetime import datetime
import os
import threading
import time
from deepface import DeepFace
import subprocess
import signal
import sys # Adicionado para garantir que o Python correto é usado
import cv2 # Importante para a câmara
import math # Importante para calcular a distância entre rostos

# --- 1. CONFIGURAÇÃO DA APP ---
app = Flask(__name__)
# --- NOVA CONFIGURAÇÃO DE SEGURANÇA ---
# Uma 'secret_key' é OBRIGATÓRIA para o Flask-Login
# Eu gerei uma chave aleatória aqui.
app.secret_key = os.environ.get('SECRET_KEY', 'a_chave_secreta_padrao_deve_ser_trocada_em_producao')

# --- CONFIGURAÇÃO DE DIRETÓRIOS (Vindo do config.py) ---
ADS_DIR = config.ADS_IMAGES_DIR
TEMPLATES_DIR = 'templates'
IMAGE_DIR = config.FACE_IMAGES_DIR

# --- 1.5. CONFIGURAÇÃO DO LOGIN MANAGER ---
login_manager = LoginManager()
login_manager.init_app(app)
# Se um utilizador não autenticado tentar aceder a uma página protegida,
# ele será redirecionado para a página de 'login'.
login_manager.login_view = 'login'
# Mensagem que será exibida (opcional)
login_manager.login_message = 'Por favor, inicie sessão para aceder a esta página.'

# --- 1.6. CLASSE DE UTILIZADOR (para o Flask-Login) ---
class User(UserMixin):
    """
    Eu criei esta classe para representar um utilizador,
    conforme exigido pelo Flask-Login.
    """
    def __init__(self, id, username):
        self.id = id
        self.username = username

@login_manager.user_loader
def load_user(user_id):
    """
    Esta função é como o Flask-Login "lembra"
    quem é o utilizador entre os pedidos.
    """
    conn = None; cursor = None
    try:
        conn = mysql.connector.connect(
            host=config.DB_HOST, port=config.DB_PORT,
            user=config.DB_USER, password=config.DB_PASS,
            database=config.DB_NAME
        )
        cursor = conn.cursor(dictionary=True) # dictionary=True facilita
        cursor.execute("SELECT * FROM users WHERE id = %s", (user_id,))
        user_data = cursor.fetchone()
        if user_data:
            return User(id=user_data['id'], username=user_data['username'])
        return None
    except Exception as e:
        print(f"Erro ao carregar utilizador: {e}")
        return None
    finally:
        if cursor: cursor.close()
        if conn and conn.is_connected(): conn.close()

# --- 1.7. CONFIGURAÇÃO DOS "SERVIÇOS" (Ajustado) ---
processor_log = [f"[{datetime.now().strftime('%H:%M:%S')}] Painel de controlo iniciado."]
log_lock = threading.Lock()

# Serviço de Análise (IA)
analysis_thread = None
analysis_stop_event = threading.Event()

# Serviço de Captura (Câmara)
capture_thread = None
capture_stop_event = threading.Event()

# --- FUNÇÃO DE AJUDA: Resposta sem Cache ---
def jsonify_no_cache(data):
    """Retorna JSON com headers para evitar cache do navegador"""
    response = make_response(jsonify(data))
    response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
    response.headers['Pragma'] = 'no-cache'
    response.headers['Expires'] = '0'
    return response

# --- 2. LÓGICA DO SIMULADOR (Sem alteração) ---
def get_top_3_profiles(forced_day=None, forced_hour=None):
    # (O código desta função permanece o mesmo)
    conn = None; cursor = None
    try:
        params = []
        sql_query = "SELECT perfil, COUNT(id) as contagem FROM perfil_publico WHERE "
        if forced_day and forced_hour:
            sql_query += " DAYOFWEEK(data) = %s AND HOUR(hora) = %s "
            params = [int(forced_day), int(forced_hour)]
            hour_analyzed = f"{int(forced_hour)}:00h (Histórico Completo)"
        else:
            now = datetime.now()
            sql_query += " DAYOFWEEK(data) = %s AND HOUR(hora) = %s AND data BETWEEN (CURDATE() - INTERVAL 30 DAY) AND CURDATE() "
            params = [now.isoweekday() % 7 + 1, now.hour]
            hour_analyzed = f"{now.hour}:00h (Últimos 30 dias)"
        sql_query += " GROUP BY perfil ORDER BY contagem DESC LIMIT 3;"
        conn = mysql.connector.connect(host=config.DB_HOST, port=config.DB_PORT, user=config.DB_USER, password=config.DB_PASS, database=config.DB_NAME)
        cursor = conn.cursor()
        cursor.execute(sql_query, params)
        results = cursor.fetchall()
        return results, hour_analyzed
    except (mysql.connector.Error, ValueError) as err:
        print(f"Erro na lógica da base de dados: {err}")
        return None, None
    finally:
        if cursor: cursor.close()
        if conn and conn.is_connected(): conn.close()

# --- 3. FUNÇÕES DE AJUDA DO SIMULADOR (Sem alteração) ---
def find_random_ad_for_profile(profile_name):
    # (O código desta função permanece o mesmo)
    try:
        all_files = os.listdir(ADS_DIR)
        matches = [f for f in all_files if f.startswith(profile_name)]
        if matches: return random.choice(matches)
        else: return None
    except FileNotFoundError: return None

def find_any_random_ad():
    # (O código desta função permanece o mesmo)
    try:
        all_files = os.listdir(ADS_DIR)
        valid_files = [f for f in all_files if not f.startswith('.')]
        if valid_files: return random.choice(valid_files)
        else: return None
    except FileNotFoundError: return None

# --- 4. FUNÇÕES DE AJUDA DO PROCESSADOR DE IA (Sem alteração) ---
def log_message(message):
    global processor_log
    with log_lock:
        processor_log.insert(0, f"[{datetime.now().strftime('%H:%M:%S')}] {message}")
        if len(processor_log) > 100: processor_log.pop()

def get_age_range(age):
    if 0 <= age <= 10: return 'Faixa 01'
    elif 11 <= age <= 15: return 'Faixa 02'
    elif 16 <= age <= 20: return 'Faixa 03'
    elif 21 <= age <= 25: return 'Faixa 04'
    elif 26 <= age <= 40: return 'Faixa 05'
    elif 41 <= age <= 60: return 'Faixa 06'
    elif 61 <= age <= 120: return 'Faixa 07'
    else: return None

def get_sex_classification(gender_str):
    if gender_str == 'Man': return 'H'
    if gender_str == 'Woman': return 'M'
    return None

def create_profile(sex_class, age_range):
    if not sex_class or not age_range: return None
    range_number = age_range.split(' ')[1]
    return f"{sex_class}{range_number}"

def translate_emotion(emotion_en):
    mapping = {'happy': 'Alegre', 'sad': 'Triste', 'angry': 'Com raiva',
               'fear': 'Medrosa', 'disgust': 'Com nojo', 'surprise': 'Surpresa',
               'neutral': 'Neutra'}
    return mapping.get(emotion_en, emotion_en)

def translate_race(race_en):
    mapping = {'white': 'Branco', 'black': 'Negro', 'latino hispanic': 'Pardo',
               'asian': 'Asiático', 'indian': 'Indiano', 
               'middle eastern': 'Oriente Médio'}
    return mapping.get(race_en, race_en)

# --- 5. WORKERS (THREADS EM BACKGROUND) ---

# Worker 1: Análise de IA (DeepFace) - Sem Alteração
def processor_worker_loop(stop_event):
    log_message("Thread do processador de IA iniciada.")
    while not stop_event.is_set():
        try:
            if not os.path.isdir(IMAGE_DIR):
                log_message(f"Erro: O diretório '{IMAGE_DIR}' não foi encontrado.")
                stop_event.wait(5) # Espera reduzida
                continue
            filenames = os.listdir(IMAGE_DIR)
            image_files = [f for f in filenames if f.lower().endswith(('.jpg', '.jpeg', '.png'))]
            if not image_files:
                # log_message("Nenhum ficheiro novo. A aguardar...") # Reduzir spam no log
                stop_event.wait(2) # Verifica a cada 2s
                continue
            
            log_message(f"Encontrados {len(image_files)} ficheiros. A iniciar processamento...")
            for filename in image_files:
                if stop_event.is_set(): break
                filepath = os.path.join(IMAGE_DIR, filename)
                conn = None; cursor = None
                try:
                    # Verifica se o arquivo ainda existe
                    if not os.path.exists(filepath): continue

                    log_message(f"A analisar: {filename}")
                    analysis = DeepFace.analyze(img_path=filepath, actions=['age', 'gender', 'race', 'emotion'], enforce_detection=True)
                    result = analysis[0]
                    age = int(result['age']); gender = get_sex_classification(result['dominant_gender'])
                    skin_tone = translate_race(result['dominant_race']); emotion = translate_emotion(result['dominant_emotion'])
                    glasses = "N/A"
                    m_time = os.path.getmtime(filepath); timestamp = datetime.fromtimestamp(m_time)
                    file_date = timestamp.date(); file_time = timestamp.time()
                    age_range = get_age_range(age); profile = create_profile(gender, age_range)
                    
                    if not profile: raise Exception("Não foi possível gerar perfil")
                    
                    data_to_insert = (file_date, file_time, gender, age, profile, glasses, skin_tone, emotion, filename)
                    conn = mysql.connector.connect(host=config.DB_HOST, port=config.DB_PORT, user=config.DB_USER, password=config.DB_PASS, database=config.DB_NAME)
                    cursor = conn.cursor()
                    sql_insert_query = "INSERT INTO perfil_publico (data, hora, sexo, idade, perfil, oculos, pele, sentimento, nomedoarquivo) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)"
                    cursor.execute(sql_insert_query, data_to_insert)
                    conn.commit()
                    log_message(f"SUCESSO: '{filename}' guardado.")
                    
                    try:
                        os.remove(filepath)
                        log_message(f"Ficheiro excluído.")
                    except OSError as e:
                         log_message(f"Erro ao excluir ficheiro: {e}")

                except Exception as e:
                    log_message(f"FALHA ao processar '{filename}': {e}")
                    if "Face could not be detected" in str(e):
                        try: os.remove(filepath); log_message("Ficheiro inválido removido.")
                        except: pass
                finally:
                    if cursor: cursor.close()
                    if conn and conn.is_connected(): conn.close()
            stop_event.wait(1)
        except Exception as e:
            log_message(f"ERRO CRÍTICO no loop de IA: {e}")
            stop_event.wait(5) # Espera apenas 5s
    log_message("Thread do processador de IA finalizada.")


# Worker 2: Captura de Câmera (OpenCV) - CORRIGIDO PARA CAPTURA RÁPIDA
def capture_worker_loop(stop_event):
    log_message("Thread de Captura de Câmara iniciada.")
    
    if not os.path.exists(IMAGE_DIR):
        os.makedirs(IMAGE_DIR)
        log_message(f"Diretório '{IMAGE_DIR}' criado.")

    caminho_cascade = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
    face_cascade = cv2.CascadeClassifier(caminho_cascade)

    url = config.CAMERA_RTSP_URL
    log_message(f"A ligar à câmara: {url} ...")
    
    cap = cv2.VideoCapture(url)
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

    if not cap.isOpened():
        log_message("ERRO: Não foi possível abrir a câmara. Verifique a URL RTSP.")
        return

    log_message("Câmara ligada com sucesso. A janela 'Monitoramento' deve abrir.")
    contador = 0
    
    # --- PARÂMETROS DE OTIMIZAÇÃO (Anti-Duplicidade) ---
    DISTANCIA_MINIMA = 80 # Distância em pixels para considerar o mesmo rosto
    TEMPO_ESQUECIMENTO = 5.0 # Segundos para "esquecer" um rosto
    rostos_recentes = [] # Memória de curto prazo: [{'cx': 100, 'cy': 200, 'time': 12345}]
    
    try:
        while not stop_event.is_set():
            ret, frame = cap.read()
            if not ret:
                log_message("Erro ao ler frame da câmara. A tentar religar em 5s...")
                time.sleep(5)
                cap.release()
                cap = cv2.VideoCapture(url)
                continue

            # --- OTIMIZAÇÃO DE VÍDEO ---
            # Redimensiona APENAS se o frame for válido (o que é garantido pelo 'if not ret' acima)
            try:
                frame_small = cv2.resize(frame, (640, 480))
            except cv2.error:
                # Caso o frame venha vazio ou corrompido
                continue
                
            gray = cv2.cvtColor(frame_small, cv2.COLOR_BGR2GRAY)
            faces = face_cascade.detectMultiScale(gray, 1.1, 5, minSize=(30, 30))
            
            tempo_atual = time.time()
            
            # Limpeza da memória: Remove rostos antigos
            rostos_recentes = [r for r in rostos_recentes if tempo_atual - r['time'] < TEMPO_ESQUECIMENTO]

            for (xs, ys, ws, hs) in faces:
                # Escalar coordenadas de volta para o tamanho original
                # Como redimensionamos para 640x480, precisamos calcular a escala correta
                # Assumindo que a proporção se mantém, calculamos a escala baseada na largura
                scale_x = frame.shape[1] / 640
                scale_y = frame.shape[0] / 480
                
                x = int(xs * scale_x)
                y = int(ys * scale_y)
                w = int(ws * scale_x)
                h = int(hs * scale_y)

                # Calcular o centro do rosto atual
                centro_x = x + w // 2
                centro_y = y + h // 2
                
                # --- Lógica Anti-Duplicidade ---
                ja_salvo = False
                for r in rostos_recentes:
                    distancia = math.sqrt((centro_x - r['cx'])**2 + (centro_y - r['cy'])**2)
                    if distancia < DISTANCIA_MINIMA:
                        ja_salvo = True
                        # Atualiza a posição e tempo para continuar a rastrear
                        r['time'] = tempo_atual
                        r['cx'] = centro_x
                        r['cy'] = centro_y
                        break 
                
                if not ja_salvo:
                    # É um NOVO rosto!
                    rostos_recentes.append({'cx': centro_x, 'cy': centro_y, 'time': tempo_atual})
                    
                    # 2. Guarda a imagem (Recorte da ORIGINAL, alta qualidade)
                    # Verifica limites da imagem para evitar erro de recorte
                    y_end = min(y + h, frame.shape[0])
                    x_end = min(x + w, frame.shape[1])
                    rosto_recortado = frame[y:y_end, x:x_end]
                    
                    if rosto_recortado.size > 0:
                        nome_arquivo = f"rosto_{int(tempo_atual * 1000)}_{contador}.jpg"
                        caminho_completo = os.path.join(IMAGE_DIR, nome_arquivo)
                        cv2.imwrite(caminho_completo, rosto_recortado)
                        # log_message(f"Novo rosto capturado: {nome_arquivo}")
                        contador += 1
                    
                    # Desenha retângulo VERDE (Novo/Guardado)
                    cv2.rectangle(frame_small, (xs, ys), (xs+ws, ys+hs), (0, 255, 0), 2)
                else:
                    # Desenha retângulo VERMELHO (Ignorado/Duplicado)
                    cv2.rectangle(frame_small, (xs, ys), (xs+ws, ys+hs), (0, 0, 255), 1)

            # Mostrar a janela de monitoramento
            # IMPORTANTE: cv2.imshow deve estar aqui, depois de frame_small ser definido
            cv2.imshow('Monitoramento de Camera (Servidor)', frame_small)
            
            # Necessário para processar eventos da janela
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break

    except Exception as e:
        log_message(f"Erro crítico na captura: {e}")
    finally:
        cap.release()
        cv2.destroyAllWindows() # Fecha a janela ao terminar
        log_message("Thread de Captura finalizada. Câmara libertada.")


# --- ROTAS PÚBLICAS E LOGIN ---

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated: return redirect(url_for('monitor'))
    if request.method == 'POST':
        username = request.form.get('username'); password = request.form.get('password')
        conn = None; cursor = None
        try:
            conn = mysql.connector.connect(host=config.DB_HOST, port=config.DB_PORT, user=config.DB_USER, password=config.DB_PASS, database=config.DB_NAME)
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT * FROM users WHERE username = %s", (username,))
            user_data = cursor.fetchone()
            if user_data and check_password_hash(user_data['password_hash'], password):
                user = User(id=user_data['id'], username=user_data['username'])
                login_user(user)
                return redirect(url_for('monitor'))
            else: flash('Utilizador ou palavra-passe inválidos.', 'danger')
        except Exception as e: flash('Erro ao tentar iniciar sessão.', 'danger')
        finally:
            if cursor: cursor.close()
            if conn and conn.is_connected(): conn.close()
    return render_template('login.html')

@app.route('/logout')
@login_required # Só pode deslogar quem está logado
def logout():
    logout_user()
    return redirect(url_for('login'))

@app.route('/painel')
def painel():
    """
    NOVA Rota PÚBLICA: '/painel'
    Esta é a nova página para o público.
    """
    return render_template('painel.html')

# Esta rota continua PÚBLICA para que o 'painel.html' funcione
@app.route('/publicidade/<filename>')
def serve_ad_image(filename):
    return send_from_directory(ADS_DIR, filename)

# Esta API é chamada pelo painel público, então deve ser PÚBLICA
@app.route('/get-ad-profile')
def get_ad_profile():
    # ... (código da API permanece o mesmo) ...
    test_day = request.args.get('dia'); test_hour = request.args.get('hora')
    top_profiles_data, hour_used = get_top_3_profiles(test_day, test_hour)
    chosen_profile = None; filename_to_show = None
    if top_profiles_data:
        profile_list = [row[0] for row in top_profiles_data]; chosen_profile = random.choice(profile_list)
        filename_to_show = find_random_ad_for_profile(chosen_profile)
    if not filename_to_show:
        chosen_profile = "Perfil Simulado"; filename_to_show = find_any_random_ad()
    if not filename_to_show:
        filename_to_show = "default.png"; chosen_profile = "Nenhum anúncio"
    return jsonify_no_cache({"profile": chosen_profile, "hour_analyzed": hour_used, "filename": filename_to_show})

# --- 7. ROTAS PROTEGIDAS (Simulador, Dashboard, Monitor) ---

@app.route('/')
@login_required # <-- Rota PROTEGIDA
def index():
    """
    Rota do Simulador (antiga '/')
    Agora está protegida por login.
    """
    return render_template('index.html')

@app.route('/dashboard')
@login_required # <-- Rota PROTEGIDA
def dashboard():
    return render_template('dashboard.html')

@app.route('/monitor')
@login_required # <-- Rota PROTEGIDA
def monitor():
    return render_template('monitor.html')

# --- 8. APIS PROTEGIDAS (Controle e Dashboard) ---

# Todas as APIs de dados e controle agora exigem login.
@app.route('/api/processor-status')
@login_required
def api_processor_status():
    global analysis_thread, capture_thread
    analysis_status = "Rodando" if analysis_thread and analysis_thread.is_alive() else "Parado"
    capture_status = "Rodando" if capture_thread and capture_thread.is_alive() else "Parado"
    with log_lock:
        return jsonify_no_cache({
            "analysis_status": analysis_status,
            "capture_status": capture_status,
            "log": processor_log
        })

@app.route('/api/start-analysis', methods=['POST'])
@login_required
def start_analysis_worker():
    global analysis_thread, analysis_stop_event
    log_message("Recebida requisição para INICIAR Análise...")
    if analysis_thread and analysis_thread.is_alive():
        log_message("Serviço de Análise já está rodando.")
        return jsonify_no_cache({"status": "já rodando"}), 400
    analysis_stop_event = threading.Event()
    analysis_thread = threading.Thread(target=processor_worker_loop, args=(analysis_stop_event,), daemon=True)
    analysis_thread.start()
    log_message("Serviço de Análise iniciado.")
    return jsonify_no_cache({"status": "iniciado"})

@app.route('/api/stop-analysis', methods=['POST'])
@login_required
def stop_analysis_worker():
    global analysis_thread, analysis_stop_event
    log_message("Recebida requisição para PARAR Análise...")
    if not analysis_thread or not analysis_thread.is_alive():
        log_message("Serviço de Análise já está parado.")
        return jsonify_no_cache({"status": "já parado"}), 400
    analysis_stop_event.set()
    analysis_thread.join(timeout=5)
    analysis_thread = None # Força a variável a None para atualizar o status
    log_message("Serviço de Análise parado.")
    return jsonify_no_cache({"status": "parado"})

@app.route('/api/start-capture', methods=['POST'])
@login_required
def start_capture_worker():
    global capture_thread, capture_stop_event
    log_message("Recebida requisição para INICIAR Captura...")
    if capture_thread and capture_thread.is_alive():
        log_message("Serviço de Captura já está rodando.")
        return jsonify_no_cache({"status": "já rodando"}), 400
    capture_stop_event = threading.Event()
    capture_thread = threading.Thread(target=capture_worker_loop, args=(capture_stop_event,), daemon=True)
    capture_thread.start()
    return jsonify_no_cache({"status": "iniciado"})

@app.route('/api/stop-capture', methods=['POST'])
@login_required
def stop_capture_worker():
    global capture_thread, capture_stop_event
    log_message("Recebida requisição para PARAR Captura...")
    if not capture_thread or not capture_thread.is_alive():
        log_message("Serviço de Captura já está parado.")
        return jsonify_no_cache({"status": "já parado"}), 400
    capture_stop_event.set()
    capture_thread.join(timeout=5)
    log_message("Serviço de Captura parado.")
    capture_thread = None # Força a variável a None para atualizar o status
    return jsonify_no_cache({"status": "parado"})

# --- APIs do Dashboard (TODAS PROTEGIDAS) ---

@app.route('/api/top-profiles')
@login_required
def api_top_profiles():
    # ... (código da API omitido por brevidade) ...
    conn = None; cursor = None
    try:
        conn = mysql.connector.connect(host=config.DB_HOST, port=config.DB_PORT, user=config.DB_USER, password=config.DB_PASS, database=config.DB_NAME)
        cursor = conn.cursor()
        sql_query = "SELECT perfil, COUNT(id) as contagem FROM perfil_publico WHERE perfil IS NOT NULL GROUP BY perfil ORDER BY contagem DESC LIMIT 10;"
        cursor.execute(sql_query)
        results = cursor.fetchall()
        labels = [row[0] for row in results]; data = [row[1] for row in results]
        return jsonify_no_cache({"labels": labels, "data": data})
    except Exception as err: return jsonify_no_cache({"error": str(err)}), 500
    finally:
        if cursor: cursor.close()
        if conn and conn.is_connected(): conn.close()

@app.route('/api/gender-distribution')
@login_required
def api_gender_distribution():
    # ... (código da API omitido por brevidade) ...
    conn = None; cursor = None
    try:
        conn = mysql.connector.connect(host=config.DB_HOST, port=config.DB_PORT, user=config.DB_USER, password=config.DB_PASS, database=config.DB_NAME)
        cursor = conn.cursor()
        sql_query = "SELECT sexo, COUNT(id) as contagem FROM perfil_publico WHERE sexo IS NOT NULL GROUP BY sexo;"
        cursor.execute(sql_query)
        results = cursor.fetchall()
        labels = [row[0] for row in results]; data = [row[1] for row in results]
        return jsonify_no_cache({"labels": labels, "data": data})
    except Exception as err: return jsonify_no_cache({"error": str(err)}), 500
    finally:
        if cursor: cursor.close()
        if conn and conn.is_connected(): conn.close()

@app.route('/api/age-range-distribution')
@login_required
def api_age_range_distribution():
    # ... (código da API omitido por brevidade) ...
    conn = None; cursor = None
    try:
        conn = mysql.connector.connect(host=config.DB_HOST, port=config.DB_PORT, user=config.DB_USER, password=config.DB_PASS, database=config.DB_NAME)
        cursor = conn.cursor()
        sql_query = "SELECT SUBSTRING(perfil, 2, 2) as faixa_num, COUNT(id) as contagem FROM perfil_publico WHERE perfil IS NOT NULL GROUP BY faixa_num ORDER BY faixa_num ASC;"
        cursor.execute(sql_query)
        results = cursor.fetchall()
        labels = [f"Faixa {row[0]}" for row in results]; data = [row[1] for row in results]
        return jsonify_no_cache({"labels": labels, "data": data})
    except Exception as err: return jsonify_no_cache({"error": str(err)}), 500
    finally:
        if cursor: cursor.close()
        if conn and conn.is_connected(): conn.close()
        
@app.route('/api/all-profiles')
@login_required
def api_all_profiles():
    # ... (código da API omitido por brevidade) ...
    conn = None; cursor = None
    try:
        conn = mysql.connector.connect(host=config.DB_HOST, port=config.DB_PORT, user=config.DB_USER, password=config.DB_PASS, database=config.DB_NAME)
        cursor = conn.cursor()
        sql_query = "SELECT DISTINCT perfil FROM perfil_publico WHERE perfil IS NOT NULL ORDER BY perfil;"
        cursor.execute(sql_query)
        profiles = [row[0] for row in cursor.fetchall()]
        return jsonify_no_cache(profiles)
    except Exception as err: return jsonify_no_cache({"error": str(err)}), 500
    finally:
        if cursor: cursor.close()
        if conn and conn.is_connected(): conn.close()

@app.route('/api/top3-by-slot')
@login_required
def api_top3_by_slot():
    # ... (código da API omitido por brevidade) ...
    dia = request.args.get('dia'); hora = request.args.get('hora')
    if not dia or not hora: return jsonify_no_cache({"error": "Parâmetros 'dia' e 'hora' são obrigatórios"}), 400
    conn = None; cursor = None
    try:
        conn = mysql.connector.connect(host=config.DB_HOST, port=config.DB_PORT, user=config.DB_USER, password=config.DB_PASS, database=config.DB_NAME)
        cursor = conn.cursor()
        sql_query = "SELECT perfil, COUNT(id) as contagem FROM perfil_publico WHERE DAYOFWEEK(data) = %s AND HOUR(hora) = %s GROUP BY perfil ORDER BY contagem DESC LIMIT 3;"
        cursor.execute(sql_query, (dia, hora))
        results = cursor.fetchall()
        data = [{"perfil": row[0], "contagem": row[1]} for row in results]
        return jsonify_no_cache(data)
    except Exception as err: return jsonify_no_cache({"error": str(err)}), 500
    finally:
        if cursor: cursor.close()
        if conn and conn.is_connected(): conn.close()

@app.route('/api/profile-activity')
@login_required
def api_profile_activity():
    # ... (código da API omitido por brevidade) ...
    perfil = request.args.get('perfil')
    if not perfil: return jsonify_no_cache({"error": "Parâmetro 'perfil' é obrigatório"}), 400
    conn = None; cursor = None
    try:
        conn = mysql.connector.connect(host=config.DB_HOST, port=config.DB_PORT, user=config.DB_USER, password=config.DB_PASS, database=config.DB_NAME)
        cursor = conn.cursor()
        sql_query = "SELECT DAYOFWEEK(data) as dia_semana, HOUR(hora) as hora_dia, COUNT(id) as contagem FROM perfil_publico WHERE perfil = %s GROUP BY dia_semana, hora_dia;"
        cursor.execute(sql_query, (perfil,))
        results = cursor.fetchall()
        data = [{"dia": row[0], "hora": row[1], "contagem": row[2]} for row in results]
        return jsonify_no_cache(data)
    except Exception as err: return jsonify_no_cache({"error": str(err)}), 500
    finally:
        if cursor: cursor.close()
        if conn and conn.is_connected(): conn.close()

@app.route('/api/pele-por-turno')
@login_required
def api_pele_por_turno():
    # ... (código da API omitido por brevidade) ...
    conn = None; cursor = None
    try:
        conn = mysql.connector.connect(host=config.DB_HOST, port=config.DB_PORT, user=config.DB_USER, password=config.DB_PASS, database=config.DB_NAME)
        cursor = conn.cursor()
        sql_query = """
        SELECT CASE 
            WHEN TIME(hora) <= '12:00:00' THEN 'Manhã' 
            WHEN TIME(hora) <= '17:00:00' THEN 'Tarde' 
            ELSE 'Noite' 
        END as turno, 
        pele, COUNT(id) as contagem 
        FROM perfil_publico WHERE pele IS NOT NULL 
        GROUP BY turno, pele 
        ORDER BY FIELD(turno, 'Manhã', 'Tarde', 'Noite'), pele;
        """
        cursor.execute(sql_query)
        results = cursor.fetchall(); labels = ['Manhã', 'Tarde', 'Noite']; peles = sorted(list(set([row[1] for row in results]))); data_map = {}
        for pele in peles: data_map[pele] = { 'Manhã': 0, 'Tarde': 0, 'Noite': 0 }
        for row in results:
            turno, pele, contagem = row;
            if pele in data_map and turno in data_map[pele]: data_map[pele][turno] = contagem
        color_map = {'Branco': 'rgba(255, 235, 59, 0.7)','Pardo': 'rgba(66, 165, 245, 0.7)','Negro': 'rgba(102, 187, 106, 0.7)', 'Asiático': 'rgba(255, 112, 67, 0.7)','Indiano': 'rgba(171, 71, 188, 0.7)','Oriente Médio': 'rgba(239, 83, 80, 0.7)'}
        datasets = []
        for pele in peles:
            datasets.append({"label": pele, "data": [data_map[pele]['Manhã'], data_map[pele]['Tarde'], data_map[pele]['Noite']], "backgroundColor": color_map.get(pele, 'rgba(158, 158, 158, 0.7)')})
        return jsonify_no_cache({"labels": labels, "datasets": datasets})
    except Exception as err: return jsonify_no_cache({"error": str(err)}), 500
    finally:
        if cursor: cursor.close()
        if conn and conn.is_connected(): conn.close()

@app.route('/api/sentimento-por-sexo-dia-turno')
@login_required
def api_sentimento_por_sexo_dia_turno():
    # ... (código da API omitido por brevidade) ...
    conn = None; cursor = None
    try:
        conn = mysql.connector.connect(host=config.DB_HOST, port=config.DB_PORT, user=config.DB_USER, password=config.DB_PASS, database=config.DB_NAME)
        cursor = conn.cursor()
        turno_sql = "CASE WHEN TIME(hora) <= '12:00:00' THEN 'Manhã' WHEN TIME(hora) <= '17:00:00' THEN 'Tarde' ELSE 'Noite' END"
        sql_query = f"""
        SELECT 
            sexo, 
            DAYOFWEEK(data) as dia_num, 
            {turno_sql} as turno, 
            sentimento, 
            COUNT(id) as contagem
        FROM perfil_publico 
        WHERE sentimento IS NOT NULL AND sexo IS NOT NULL 
        GROUP BY sexo, dia_num, turno, sentimento 
        ORDER BY sexo, dia_num, FIELD(turno, 'Manhã', 'Tarde', 'Noite');
        """
        cursor.execute(sql_query)
        results = cursor.fetchall()
        dia_map = {1: 'Domingo', 2: 'Segunda-feira', 3: 'Terça-feira', 4: 'Quarta-feira', 5: 'Quinta-feira', 6: 'Sexta-feira', 7: 'Sábado'}
        data = []
        for row in results:
            dia_num = row[1]
            data.append({
                "sexo": row[0], 
                "dia_semana": dia_map.get(dia_num, 'Inválido'), 
                "turno": row[2], 
                "sentimento": row[3], 
                "contagem": row[4]
            })
        return jsonify_no_cache(data)
    except Exception as err: return jsonify_no_cache({"error": str(err)}), 500
    finally:
        if cursor: cursor.close()
        if conn and conn.is_connected(): conn.close()

@app.route('/api/movimento-por-faixa-hora')
@login_required
def api_movimento_por_faixa_hora():
    # ... (código da API omitido por brevidade) ...
    dia = request.args.get('dia')
    if not dia: return jsonify_no_cache({"error": "Parâmetro 'dia' (DAYOFWEEK) é obrigatório"}), 400
    conn = None; cursor = None
    try:
        conn = mysql.connector.connect(host=config.DB_HOST, port=config.DB_PORT, user=config.DB_USER, password=config.DB_PASS, database=config.DB_NAME)
        cursor = conn.cursor()
        faixa_sql = "SUBSTRING(perfil, 2, 2)"
        sql_query = f"""
        SELECT 
            HOUR(hora) as hora_dia, 
            CONCAT('Faixa ', {faixa_sql}) as faixa, 
            COUNT(id) as contagem
        FROM perfil_publico 
        WHERE DAYOFWEEK(data) = %s AND perfil IS NOT NULL 
        GROUP BY hora_dia, faixa 
        ORDER BY hora_dia, faixa;
        """
        cursor.execute(sql_query, (dia,))
        results = cursor.fetchall()
        labels = [f"{h}h" for h in range(24)]; faixas = ['Faixa 01', 'Faixa 02', 'Faixa 03', 'Faixa 04', 'Faixa 05', 'Faixa 06', 'Faixa 07']
        color_map = {'Faixa 01': '#0D47A1','Faixa 02': '#F06292','Faixa 03': '#FFFF00','Faixa 04': '#E65100', 'Faixa 05': '#9CCC65','Faixa 06': '#42A5F5','Faixa 07': '#D81B60'}
        datasets_map = {}
        for faixa in faixas: datasets_map[faixa] = {"label": faixa, "data": [0] * 24, "backgroundColor": color_map.get(faixa)}
        for row in results:
            hora, faixa, contagem = row
            if faixa in datasets_map: datasets_map[faixa]["data"][hora] = contagem
        datasets = list(datasets_map.values())
        return jsonify_no_cache({"labels": labels, "datasets": datasets})
    except Exception as err: return jsonify_no_cache({"error": str(err)}), 500
    finally:
        if cursor: cursor.close()
        if conn and conn.is_connected(): conn.close()

# --- 9. EXECUTAR O SERVIDOR ---
if __name__ == '__main__':
    # Eu não inicio mais os serviços automaticamente.
    # Eles devem ser iniciados pelo 'monitor.html'.
    print("Iniciando o servidor Flask (Painel de Controlo v1.0)...")
    print("-----------------------------------------------------------------")
    print("Painel Público:           http://127.0.0.1:5000/painel")
    print("Acesso Admin (Login):     http://127.0.0.1:5000/login")
    print("-----------------------------------------------------------------")
    print("Páginas protegidas (após login):")
    print("  -> Painel de Controlo:  http://127.0.0.1:5000/monitor")
    print("  -> Dashboard:           http://127.0.0.1:5000/dashboard")
    print("  -> Simulador Antigo:    http://127.0.0.1:5000/")
    print("-----------------------------------------------------------------")
    
    # IMPORTANTE: 'debug=False' é OBRIGATÓRIO para que
    # o 'threading' e 'subprocess' funcionem corretamente.
    app.run(debug=False, port=5000, host='0.0.0.0')