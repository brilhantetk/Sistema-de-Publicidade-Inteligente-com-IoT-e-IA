# Eu importo as bibliotecas necessárias:
# - 'mysql.connector' para o banco
# - 'config' para as senhas do banco
# - 'generate_password_hash' para gerar o novo hash seguro
# - 'getpass' para esconder a senha enquanto você digita
import mysql.connector
import config
from werkzeug.security import generate_password_hash
from getpass import getpass


def reset_admin_password():
    """
    Eu criei esta função para gerar um novo hash de senha
    e atualizá-lo diretamente no banco de dados.
    """

    print("--- Ferramenta de Reset da Senha do Admin ---")

    try:
        # 1. Eu peço a nova senha (ela ficará oculta)
        password = getpass("Digite a nova senha para o usuário 'admin': ")
        if not password:
            print("Senha não pode ser vazia. Abortando.")
            return

        # 2. Eu gero o novo hash usando a SUA versão do 'werkzeug'
        # Eu deixo o 'werkzeug' escolher o método mais seguro
        new_hash = generate_password_hash(password)

        print("Hash gerado com sucesso. Conectando ao banco de dados...")

        # 3. Eu conecto ao banco
        conn = mysql.connector.connect(
            host=config.DB_HOST,
            port=config.DB_PORT,
            user=config.DB_USER,
            password=config.DB_PASS,
            database=config.DB_NAME
        )
        cursor = conn.cursor()

        # 4. Eu atualizo o hash do 'admin' no banco
        sql_update_query = """
        UPDATE users 
        SET password_hash = %s 
        WHERE username = 'admin'
        """

        cursor.execute(sql_update_query, (new_hash,))

        # 5. Eu salvo a mudança
        conn.commit()

        if cursor.rowcount > 0:
            print("\n--- SUCESSO! ---")
            print("A senha do usuário 'admin' foi atualizada no banco.")
        else:
            print("\n--- AVISO ---")
            print("O usuário 'admin' não foi encontrado no banco.")
            print("Verifique se você executou o 'setup_users.sql' primeiro.")

    except mysql.connector.Error as err:
        print(f"\nErro de MySQL: {err}")
        if conn:
            conn.rollback()
    except Exception as e:
        print(f"\nUm erro inesperado ocorreu: {e}")
    finally:
        if 'cursor' in locals() and cursor:
            cursor.close()
        if 'conn' in locals() and conn.is_connected():
            conn.close()


# Eu chamo a função quando o script é executado
if __name__ == "__main__":
    reset_admin_password()
