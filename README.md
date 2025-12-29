# 🎯 MIRA - Data Intelligence & Monitoring System

![Status](https://img.shields.io/badge/Status-MVP%20Operational-green)
![Python](https://img.shields.io/badge/Python-3.10%2B-blue)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED)
![Sources](https://img.shields.io/badge/Sources-MercadoLivre%20%7C%20Amazon-orange)

> **MIRA (Monitoring Intent for Revenue Automation)** é um ecossistema de inteligência de mercado *end-to-end* que combina monitoramento de preços multi-plataforma com automação de conteúdo via IA.

---

## 🧠 Metodologia AI-First Engineering

Este projeto foi desenvolvido utilizando uma abordagem **AI-First**.
Atuei como **Arquiteto de Soluções e Engenheiro de Prompt**, orquestrando LLMs para acelerar o desenvolvimento de pipelines complexos, focando 80% do tempo em **Lógica de Negócio e Arquitetura** e delegando a implementação de sintaxe repetitiva.

### 🏗️ Arquitetura do Sistema

O MIRA opera em quatro camadas estratégicas:

1.  **Multi-Source Ingestion (The Crawlers):**
    * **Scrapy & Playwright:** Spiders modulares para **Mercado Livre** e **Amazon**.
    * *Feature "Sniper":* Lógica avançada de *clipboard hijacking* para capturar links de afiliados ocultos em SPAs.
    * **Resiliência:** Rotação de User-Agents e tratamento de layouts dinâmicos (`settings.py` otimizado).

2.  **Data Warehouse (The Brain):**
    * **PostgreSQL** modelado para alta performance (UPSERT).
    * Pipeline de dados idempotente (`pipelines.py`) garantindo integridade histórica e evitando duplicatas.

3.  **Content Engine (The Voice):**
    * Módulo de automação (`content_engine.py`) que detecta oportunidades de arbitragem ("Gap de Preço") e gera rascunhos de posts para redes sociais automaticamente.

4.  **Visualization (The Face):**
    * Dashboard interativo em **Streamlit** (Dark Mode) para análise de KPIs.
    * Métricas de "Lucratividade Estimada" e gestão de links monetizados.

---

## 📂 Estrutura do Projeto

```text
src/
├── spiders/           # Robôs de Coleta
│   ├── amazon_spider.py
│   └── ml_spider.py
├── content_engine.py  # Automação de Marketing (GenAI)
├── link_generator.py  # Lógica Sniper (Afiliados)
├── dashboard.py       # Visualização de Dados
├── pipelines.py       # Conexão com Banco de Dados
├── settings.py        # Configurações Anti-Bloqueio
└── main.py            # API Gateway

🛠️ Tech Stack
Linguagem: Python 3.10+

Web Scraping: Scrapy, Playwright

Backend/API: FastAPI

Database: PostgreSQL

GenAI/Automation: Python Custom Engine

Dashboard: Streamlit, Plotly

Infra: Docker & Docker Compose

## ⚡ Performance & Otimização (Resource Efficiency)

O projeto foi arquitetado levando em consideração restrições de hardware (Desenvolvido em ambiente i5 8th Gen / 12GB RAM).
Para garantir a fluidez do ecossistema Docker sem estourar a memória, foram aplicadas as seguintes estratégias de engenharia:

* **Scrapy vs Selenium:** Escolha do **Scrapy** (Assíncrono) para a coleta massiva de dados, consumindo até 90% menos RAM que navegadores automatizados tradicionais.
* **Playwright On-Demand:** Uso cirúrgico de navegadores headless apenas onde necessário (geração de links e renderização de SPAs complexas), liberando recursos logo após o uso.
* **PostgreSQL Tuning:** Banco de dados otimizado para operações de escrita em lote (Batch Upsert), reduzindo o I/O de disco e uso de processador.
* **Streamlit Caching:** Implementação agressiva de cache (`@st.cache_data`) no Dashboard para evitar recálculos pesados em tempo real.

🚀 Como Rodar Localmente
Este projeto utiliza Docker para garantir portabilidade.

Clone o repositório:

Bash

git clone [https://github.com/seu-usuario/mira-data-intelligence.git](https://github.com/seu-usuario/mira-data-intelligence.git)
cd mira-data-intelligence
Configure as Variáveis de Ambiente: Renomeie o arquivo .env.example para .env e configure suas credenciais locais:

Bash

cp .env.example .env
# Edite o arquivo .env com suas senhas do PostgreSQL
Suba o Ambiente (Docker):

Bash

docker-compose up -d --build
Acesse as interfaces:

📊 Dashboard: http://localhost:8501

🔌 API Docs: http://localhost:8000/docs

🔒 Aviso Legal
Este é um projeto de Portfólio de Engenharia de Dados. Algumas lógicas de extração foram desenvolvidas para fins educacionais e de demonstração de capacidade técnica em engenharia reversa e automação.

Developed by Richard - Data Engineer & AI Orchestrator