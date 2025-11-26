# Sistema de Publicidade Inteligente com IoT e IA

Este projeto é uma solução completa de **IoT e Inteligência Artificial**
desenvolvida como Trabalho Final da disciplina de \"Internet das Coisas
e Aplicações de IA (Big Data)\".

O sistema monitoriza um ambiente em tempo real através de câmaras,
utiliza **Visão Computacional** para detetar rostos e **Deep Learning**
para analisar o perfil do público (género, idade, etnia e emoção). Com
base nestes dados (Big Data), um painel exibe publicidade direcionada e
um dashboard administrativo oferece insights detalhados sobre o fluxo de
pessoas.

## 🏗️ Arquitetura da Solução

O projeto é dividido em três módulos principais que operam em paralelo:

1.  **Módulo de Captura (Edge Computing):**

    -   Script: capturar.py

    -   Responsabilidade: Conecta-se a uma câmara IP (Intelbras iME 360C
        ou outras com suporte RTSP) via RTSP, controla a captura dos
        rostos dos visitantes e guarda as imagens recortadas numa pasta
        monitorizada para posterior análise de perfil.

2.  **Módulo de Análise (AI Worker):**

    -   Script: app.py (Thread em Background) / Projeto_IA_Analise.ipynb

    -   Responsabilidade: Controla a análise das imagens, identificação
        dos perfis (idade, género, emoção, etnia) utilizando a
        biblioteca **DeepFace** e armazenamento dos dados estruturados
        na base de dados **MySQL**.

3.  **Módulo de Aplicação e Visualização (Web Server):**

    -   Script: app.py (Servidor Flask)

    -   Responsabilidade:

        -   **Painel Público (/painel):** Exibe publicidade direcionada
            ao perfil predominante no local.

        -   **Dashboard (/dashboard):** Gráficos interativos
            (Chart.js/Plotly) para análise de dados (fluxo por hora,
            sentimento, etnia, etc.).

        -   **Monitor (/monitor):** Painel de controlo para
            iniciar/parar serviços e visualizar logs em tempo real.

## 🛠️ Tecnologias Utilizadas

-   **Linguagem:** Python 3.10+

-   **Framework Web:** Flask

-   **Visão Computacional:** OpenCV

-   **Inteligência Artificial:** DeepFace (TensorFlow/Keras backend)

-   **Base de Dados:** MySQL

-   **Frontend:** HTML5, CSS3, JavaScript (Chart.js, Plotly.js)

-   **Autenticação:** Flask-Login, Werkzeug Security

## 🚀 Como Executar o Projeto

### 1. Pré-requisitos

Certifique-se de ter o Python instalado e um servidor MySQL a correr.

\# Clone este repositório\
git clone
\[https://github.com/seu-usuario/seu-repositorio.git\](https://github.com/seu-usuario/seu-repositorio.git)\
cd seu-repositorio\
\
\# Crie um ambiente virtual (Recomendado)\
python -m venv venv\
\# No Windows:\
venv\\Scripts\\activate\
\# No Linux/Mac:\
source venv/bin/activate

### 2. Instalação das Dependências

Instale todas as bibliotecas necessárias:

pip install flask flask-login werkzeug mysql-connector-python deepface
opencv-python

### 3. Configuração da Base de Dados

1.  Crie uma base de dados no seu MySQL.

2.  Edite o ficheiro config.py com as suas credenciais:\
    DB_HOST = \"seu_host\"\
    DB_USER = \"seu_usuario\"\
    DB_PASS = \"sua_senha\"\
    DB_NAME = \"sua_banco\"

3.  Execute o script SQL mestre para criar as tabelas e o utilizador
    inicial:

    -   database_schema_full.sql

### 4. Configuração do Utilizador Admin

Para acessar a aplicação pema primeira vez, use:
Usuário: admin
Senha: senha12345

Se não logar, o hash da senha no script SQL pode não ser compatível com
a sua versão local. Reinicie a senha do administrador executando o comando abaixo no terminal:

python reset_admin_password.py

Siga as instruções para definir uma nova senha para o usuário admin.

### 5. Iniciando o Sistema

Execute o servidor principal:

python app.py

O sistema estará disponível nos seguintes endereços:

-   **Painel Público (Publicidade):** http://localhost:5000/painel

-   **Área Administrativa (Login):** http://localhost:5000/login

### 6. Operação

1.  Faça login na área administrativa.

2.  Você será redirecionado para o **Monitor de Serviços** (/monitor).

3.  Clique em **\"Iniciar\"** no painel \"Serviço de Captura\" para
    ligar a câmara.

4.  Clique em **\"Iniciar\"** no painel \"Serviço de Análise\" para
    começar a processar os rostos.

5.  Acompanhe os logs em tempo real no ecrã.

6.  Aceda ao **Dashboard** para ver os gráficos de análise de público.

## 📂 Estrutura de Ficheiros

/\
├── app.py \# Servidor Flask Principal (Backend + APIs + Worker IA)\
├── capturar.py \# Script de Captura de Imagens (OpenCV)\
├── config.py \# Configurações de Base de Dados\
├── reset_admin_password.py \# Utilitário para reset de senha\
├── database_schema_full.sql \# Script SQL mestre para criar o banco de
dados\
├── imagens_publicidades/ \# Pasta com as imagens dos anúncios (H01.jpg,
M02.jpg\...)\
├── imagens_rostos/ \# Pasta temporária para rostos detetados\
├── templates/ \# Ficheiros HTML (Frontend)\
│ ├── index.html \# Simulador com controlos manuais\
│ ├── dashboard.html \# Dashboard de Análise de Dados\
│ ├── monitor.html \# Painel de Controlo de Serviços e Logs\
│ ├── painel.html \# Ecrã Público de Exibição\
│ └── login.html \# Ecrã de Login\
└── README.md \# Documentação do Projeto

## 📊 Exemplos de Análises (Dashboard)

O sistema gera automaticamente gráficos para:

-   **Top 10 Perfis:** Quais perfis demográficos são mais frequentes.

-   **Fluxo por Etnia e Turno:** Análise detalhada de diversidade por
    horário (Manhã/Tarde/Noite).

-   **Movimento por Faixa Etária e Hora:** Gráfico de barras empilhadas
    para entender a idade do público ao longo do dia.

-   **Sentimentos:** Análise emocional (Alegria, Tristeza, etc.)
    separada por género e dia da semana.



# Projeto desenvolvido durante o curso de Pós Graduação em Inteligência Artificial Aplicada

# **Universidade:** UNISINOS

Disciplina: Internet das Coisas e Aplicações de IA (Big Data)

 



**Disciplina:** Internet das Coisas e Aplicações de IA (Big Data)

**Professores:** Cristiano Costa e Rodrigo Righi



**Alunos:**

\- Morgana Basso

\- Rafael Coimbra Brilhante

\- Robson Ferreira




**Data:** 22 de novembro de 2025