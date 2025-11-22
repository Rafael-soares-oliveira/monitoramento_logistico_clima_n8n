# ☔ Monitoramento Meteorológico Automatizado

![Python](https://img.shields.io/badge/Python-3.13-blue.svg?logo=python)
![n8n](https://img.shields.io/badge/n8n-Workflow-orange.svg?logo=n8n)
![Docker Image Version](https://img.shields.io/badge/Docker-Compose-blue?logo=docker)
![Astral uv](https://img.shields.io/badge/UV-Manager-purple.svg?logo=uv)
![Ruff](https://img.shields.io/badge/Ruff-Code%20Style-black?logo=ruff)

Este projeto é um sistema automatizado de prevenção de riscos logísticos (RPA). Ele monitora condições climáticas adversas em rotas críticas e notifica a equipe de operações via Telegram para tomada de decisão proativa.

## 🎯 Objetivo

Demonstrar a integração entre ferramentas de orquestração **Low-Code (n8n)** e lógica de negócios robusta em **Python (Code-first)**. Diferente de automações simples, este projeto implementa princípios de Engenharia de Software:
* **Tipagem Estática & Validação de Dados** (`Pydantic`).
* **Ambiente Isolado e Reprodutível** (`Docker` + `uv`).
* **Qualidade de Código** (Linting com `Ruff`).

## 📐 Arquitetura Híbrida

O fluxo segue o padrão de desacoplamento, onde o n8n atua como "Gerente" e o Python como "Especialista":

```mermaid
graph LR
    A[🕒 Schedule Trigger] --> B[🌍 API Geocode]
    B --> C[🌍 API Open-Meteo]
    C --> D[🐍 Python Script <br/> Validação e Regras de Negócio]
    D --> E{⚠️ Há Risco?}
    E -- Sim --> F[📱 Alerta Telegram]
    E -- Não --> G[✅ Log de Sucesso]
    F --> G
```

1. **Ingestão (n8n):** Busca dados geográficos e metereológicos (Open-Meteo).
2.  **Processamento (Python):** O script é executado dentro de um container Docker customizado, valida o JSON de entrada via Pydantic e aplica a matriz de risco.
3.  **Ação (n8n):** Recebe o output estruturado e dispara a notificação HTML formatada.

## 🛠️ Tecnologias Utilizadas

- **Orquestração:** n8n (Self-hosted via Docker)
- **Linguagem:** Python 3.13
- **Validação de Dados:** Pydantic
- **Gerenciador de Pacotes:** uv (Astral)
- **Linter/Formatter:** Ruff
- **Testes**: Pytest, Unittest
- **APIs:** Open-Meteo (Forecasting), Geocoding (Geolocation)
- **Notificação:** Telegram Bot API

## Estrutura do Projeto
``` Plaintext
├── .venv/                    # Ambiente virtual (gerenciado pelo uv)
├── workflows/                # JSON do fluxo do n8n
├── .env.example              # Arquivo com os parâmetros e credenciais dos nós do n8n
│
├── src/
│   ├── __init__.py
│   ├── logger.py             # Configuração de Logs com rotação diária
│   └── weather_logic.py      # Lógica de Negócio
│
├── tests/
│   ├── __init__.py        
│   ├── test_logger.py        # Testes do logger
│   ├── test_main_function.py # Testes da função principal
│   └── test_weather_logic.py # Testes de Regra de Negócio
│
├── logs/                     # Logs de execução
├── Dockerfile                # Imagem customizada (n8n + Python + uv)
├── docker-compose.yml        # Orquestração dos containers
├── pyproject.toml            # Dependências do projeto
└── README.md
```

## ⚙️ Como Executar

Este projeto utiliza uma imagem Docker customizada para permitir a execução de Python moderno dentro do n8n.

**Pré-requisitos**
- Docker & Docker Compose
  
**Passo a Passo**
1. Duplique o arquivo [.env.example](.env.example)
```bash
cp .env.example .env
```

2. Edite o arquivo `.env` com suas credenciais:
   - TELEGRAM_CHAT_ID: Seu ID numérico do Telegram
   - GEOCODE_API: Chave API obtida em https://geocode.maps.co/
   - STREET_NAME: Endereço, não precisa ser preciso, apenas para referência
    - CITY_NAME: Nome da cidade
    - STATE_NAME: Nome do estado
    - COUNTRY_NAME: Nome do país

3. Clone o repositório e suba os containers:
```bash
docker compose up --build -d
```

4. Acesso a n8n: Abra `http://localhost:5678` no navegador.

5. Importe o Workflow:
    - `Workflows` > `Import from File` > `workflows\weather_logistic.json`

6. No node `Telegram Message`, registre a sua credencial (Token do seu bot via @BotFather)

## 📋 Regras de Negócio (Matriz de Risco)

A lógica de decisão é versionada em código Python [src/weather_logic.py](src/weather_logic.py).

- <span style="font-weight:bold; color:red">🔴 CRÍTICO</span>:
  - Condição: Thunderstorm -> WMO Code (95, 96, 99)
  - Vento >= 70 Km/h
  - Precipitação >= 50 mm
  - Mensagem: PARAR FROTA. Risco de alagamento ou tombamento. Procure lugar seguro.

- <span style="font-weight:bold; color:yellow">🟡 ATENÇÃO</span>:
  - Condição: rain ou drizzle
  - Vento > 40 Km/h
  - Precipitação >= 10 mm
  - Probabilidade de Chuva >= 80%
  - Mensagem: REDOBRAR ATENÇÃO. Verificar vedação do baú.

- <span style="font-weight:bold; color:green">🟢 NORMAL</span>:
  - Demais condições
  - Mensagem: Seguir operação normal.

## Mensagem Saída

<img src=readme/mensagem_telegram.png style="width:300px; height=300px">