# Eu vou importar as bibliotecas necessárias.
# 'os' para interagir com o sistema (ler nomes de arquivos).
# 'mysql.connector' para conectar ao nosso banco.
# 'config' para pegar as credenciais de acesso.
# 'random' para gerar números aleatórios.
# 'datetime' para trabalhar com data e hora.
import os
import mysql.connector
import config
import random
from datetime import datetime, date, time, timedelta

# --- 1. FUNÇÕES DE CLASSIFICAÇÃO (BASEADAS NAS SUAS TABELAS) ---


def get_sex_classification(gender_id):
    """
    Eu criei esta função para converter o padrão do UTKFace (0 ou 1)
    para o padrão que você definiu na "Tabela de Sexo" (H ou M).
    """
    if gender_id == '0':
        return 'H'  # Homem
    elif gender_id == '1':
        return 'M'  # Mulher
    else:
        return None  # Ignora se o ID não for 0 ou 1


def get_age_range(age):
    """
    Eu implementei aqui a lógica da sua "Tabela de idade (anos)".
    Eu recebo a idade como um número e retorno a string da Faixa.
    """
    if 0 <= age <= 10:
        return 'Faixa 01'
    elif 11 <= age <= 15:
        return 'Faixa 02'
    elif 16 <= age <= 20:  # Ajustei de '15' para '16' conforme a tabela
        return 'Faixa 03'
    elif 21 <= age <= 25:
        return 'Faixa 04'
    elif 26 <= age <= 40:  # Ajustei de '25' para '26'
        return 'Faixa 05'
    elif 41 <= age <= 60:  # Ajustei de '40' para '41'
        return 'Faixa 06'
    elif 61 <= age <= 120:  # Ajustei de '60' para '61'
        return 'Faixa 07'
    else:
        return None  # Idades fora do intervalo


def create_profile(sex_class, age_range):
    """
    Eu criei esta função para montar o "Perfil" final,
    exatamente como no exemplo que você deu (ex: M04, H05).
    """
    if not sex_class or not age_range:
        return None

    # Pega o número da faixa (os últimos 2 dígitos, ex: '01', '04')
    range_number = age_range.split(' ')[1]

    # Concatena a classificação do sexo (H/M) com o número da faixa
    return f"{sex_class}{range_number}"

# --- 2. FUNÇÃO DE GERAÇÃO DE DADOS ALEATÓRIOS ---


def generate_random_datetime():
    """
    Eu criei esta função para gerar a data e hora aleatórias
    dentro das regras que você especificou.
    """

    # 2.1. Geração da Data Aleatória
    # Define o início e o fim do período
    start_date = date(2025, 10, 1)
    end_date = date(2025, 10, 31)

    # Calcula a diferença em dias
    total_days = (end_date - start_date).days

    # Sorteia um número de dias para adicionar à data inicial
    random_days = random.randint(0, total_days)
    random_date = start_date + timedelta(days=random_days)

    # 2.2. Geração da Hora Aleatória
    # O shopping funciona das 9h (início) às 22h (fim).
    # A última entrada que queremos considerar é às 21:59:59.
    start_hour = 9
    end_hour = 21  # (Consideramos até 21:59:59)

    # Sorteia a hora, minuto e segundo
    random_hour = random.randint(start_hour, end_hour)
    random_minute = random.randint(0, 59)
    random_second = random.randint(0, 59)

    random_time = time(random_hour, random_minute, random_second)

    # Eu retorno os dois objetos, 'date' e 'time', separados
    return random_date, random_time

# --- 3. FUNÇÃO PRINCIPAL (ORQUESTRADOR) ---


def process_and_insert_data():
    """
    Esta é a função principal que eu criei. Ela vai orquestrar
    todo o processo: pedir o caminho, ler os arquivos,
    processar os dados e inserir tudo no banco.
    """

    print("--- Iniciando o Script de População do Banco de Dados ---")

    # 3.1. Obter o caminho da pasta
    # Eu peço para você (usuário) digitar o caminho da pasta.
    path = input(
        "Por favor, cole aqui o caminho completo para a pasta UTKFace: ")

    # Eu verifico se o caminho que você digitou realmente existe.
    if not os.path.isdir(path):
        print(f"Erro: O caminho '{path}' não existe ou não é um diretório.")
        print("Script encerrado.")
        return

    print(f"Lendo arquivos do diretório: {path}")

    # Esta é a lista onde eu vou armazenar os dados para a inserção em massa.
    data_to_insert = []

    # Eu pego a lista de TODOS os arquivos dentro da pasta.
    try:
        filenames = os.listdir(path)
    except Exception as e:
        print(f"Erro ao ler o diretório: {e}")
        return

    print(f"Encontrados {len(filenames)} arquivos. Iniciando processamento...")

    # 3.2. Processar cada arquivo
    for filename in filenames:
        # Eu uso um 'try/except' por segurança.
        # Se um arquivo tiver um nome estranho (ex: '.DS_Store' no Mac),
        # ele simplesmente será ignorado e não quebrará o script.
        try:
            # O nome do arquivo é: [idade]_[sexo]_[...].jpg
            # Eu quebro o nome do arquivo usando o '_' como separador.
            parts = filename.split('_')

            # Verifico se o nome do arquivo tem pelo menos 2 partes
            if len(parts) >= 2:
                # [idade] é a primeira parte
                age = int(parts[0])
                # [sexo] é a segunda parte (0=Homem, 1=Mulher)
                gender_id = parts[1]

                # Agora eu chamo minhas funções auxiliares
                sex_class = get_sex_classification(gender_id)
                age_range = get_age_range(age)
                profile = create_profile(sex_class, age_range)

                # Gera a data e hora aleatórias
                random_date, random_time = generate_random_datetime()

                # Se o perfil foi criado com sucesso, eu adiciono à lista.
                if profile:
                    # A ordem (tupla) deve ser exatamente a mesma da query SQL
                    data_to_insert.append((
                        random_date,
                        random_time,
                        sex_class,
                        age,
                        profile
                    ))
        except (IndexError, ValueError):
            # Ignora arquivos que não seguem o padrão (ex: 'readme.txt')
            print(f"Ignorando arquivo mal formatado: {filename}")
            pass

    # 3.3. Inserir os dados no Banco
    if not data_to_insert:
        print("Nenhum dado válido foi processado. Verifique os arquivos na pasta.")
        print("Script encerrado.")
        return

    print(
        f"Processamento concluído. {len(data_to_insert)} registros válidos encontrados.")
    print("Iniciando conexão com o banco de dados para inserção...")

    conn = None
    cursor = None
    try:
        # Conecta ao banco usando as credenciais do config.py
        conn = mysql.connector.connect(
            host=config.DB_HOST,
            port=config.DB_PORT,
            user=config.DB_USER,
            password=config.DB_PASS,
            database=config.DB_NAME
        )
        cursor = conn.cursor()

        # Esta é a query (comando) SQL para inserir os dados.
        # Os '%s' são "placeholders" que serão substituídos
        # pelos valores da nossa lista 'data_to_insert'.
        sql_insert_query = """
        INSERT INTO perfil_publico 
        (data, hora, sexo, idade, perfil) 
        VALUES (%s, %s, %s, %s, %s)
        """

        # Aqui acontece a mágica da "inserção em massa".
        # Eu passo a query e a lista completa de dados de uma só vez.
        cursor.executemany(sql_insert_query, data_to_insert)

        # 'commit()' é o comando que "salva" permanentemente
        # as alterações no banco de dados.
        conn.commit()

        print("--- SUCESSO! ---")
        print(
            f"{cursor.rowcount} registros foram inseridos na tabela 'perfil_publico'.")

    except mysql.connector.Error as err:
        # Se algo der errado na conexão ou inserção.
        print(f"Erro ao inserir dados no MySQL: {err}")
        # 'rollback()' desfaz qualquer alteração que possa ter
        # sido feita nesta transação. É uma garantia de segurança.
        if conn:
            conn.rollback()
    finally:
        # Independentemente de sucesso ou erro, eu fecho o cursor e a conexão.
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()
            print("Conexão com o MySQL foi fechada.")

# --- 4. EXECUÇÃO DO SCRIPT ---


# Eu chamo a função principal quando o script é executado.
if __name__ == "__main__":
    process_and_insert_data()
