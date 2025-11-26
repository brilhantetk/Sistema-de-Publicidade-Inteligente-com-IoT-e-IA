# Eu vou importar as bibliotecas necessárias.
# 'mysql.connector' é a biblioteca que nos permite falar com o MySQL.
# 'errorcode' nos ajuda a identificar erros específicos.
# 'config' é o arquivo que acabamos de criar com as credenciais.
import mysql.connector
from mysql.connector import errorcode
import config  # Importando nossas credenciais


def setup_database():
    """
    Eu criei esta função para conectar ao banco e criar a tabela 'perfil_publico'
    se ela ainda não existir.
    """
    try:
        # 1. ESTABELECER A CONEXÃO
        # Eu estou estabelecendo a conexão com o banco de dados
        # usando as variáveis do nosso arquivo 'config.py'.
        conn = mysql.connector.connect(
            host=config.DB_HOST,
            port=config.DB_PORT,
            user=config.DB_USER,
            password=config.DB_PASS,
            database=config.DB_NAME
        )

        # Eu crio um 'cursor'. Pense nele como o 'mouse' ou o ponteiro
        # que executa nossos comandos (queries) dentro do banco de dados.
        cursor = conn.cursor()

        print(
            f"Conexão com o banco '{config.DB_NAME}' estabelecida com sucesso!")

        # 2. DEFINIR A ESTRUTURA DA TABELA
        # Esta é a 'query' (instrução SQL) para criar nossa tabela.
        # Eu estou definindo exatamente os campos que você especificou no documento[cite: 51, 52, 53, 54, 55, 56].

        # 'id' é uma CHAVE PRIMÁRIA (PRIMARY KEY) e se auto-incrementa (AUTO_INCREMENT)[cite: 51].
        # 'data' [cite: 52], 'hora' [cite: 53], 'sexo' [cite: 54], 'idade' [cite: 55] e 'perfil' [cite: 56] são definidos.
        # 'ENGINE=InnoDB' é um mecanismo de armazenamento padrão no MySQL
        # que ajuda a manter a integridade dos dados (relações, transações, etc.).
        SQL_CREATE_TABLE = """
        CREATE TABLE IF NOT EXISTS perfil_publico (
            id INT AUTO_INCREMENT PRIMARY KEY,
            data DATE,
            hora TIME,
            sexo VARCHAR(5),
            idade INT,
            perfil VARCHAR(10)
        ) ENGINE=InnoDB;
        """

        # 3. EXECUTAR A CRIAÇÃO
        # Eu executo o comando para criar a tabela.
        # Eu usei 'IF NOT EXISTS', o que é uma boa prática.
        # Isso significa: "Crie esta tabela somente se não houver outra com o mesmo nome".
        # Assim, podemos rodar este script várias vezes sem causar um erro.
        cursor.execute(SQL_CREATE_TABLE)

        print("Tabela 'perfil_publico' verificada e pronta para uso.")

    except mysql.connector.Error as err:
        # 4. TRATAMENTO DE ERROS
        # Eu adicionei um tratamento de erros. Se algo der errado
        # (senha errada, banco offline), nós veremos uma mensagem clara.
        if err.errno == errorcode.ER_ACCESS_DENIED_ERROR:
            print("Erro: Verifique se o usuário ou a senha do banco estão corretos.")
        elif err.errno == errorcode.ER_BAD_DB_ERROR:
            print(
                f"Erro: O banco de dados '{config.DB_NAME}' não foi encontrado.")
        else:
            print(f"Ocorreu um erro ao conectar ao MySQL: {err}")
    finally:
        # 5. FECHAR A CONEXÃO
        # No final ('finally'), eu sempre fecho o cursor e a conexão.
        # É uma boa prática para não deixar conexões abertas "penduradas" no servidor.
        if 'cursor' in locals() and cursor:
            cursor.close()
        if 'conn' in locals() and conn.is_connected():
            conn.close()
            print("Conexão com o MySQL foi fechada.")


# Esta linha 'if __name__ == "__main__":' é um padrão do Python
# que diz: "Execute a função setup_database() quando este
# arquivo for rodado diretamente".
if __name__ == "__main__":
    setup_database()
