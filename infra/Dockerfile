# 1. Imagem Base: Usamos a oficial do Playwright (já vem com Python e Browsers)
# Isso evita dor de cabeça instalando dependências de sistema do Chrome.
FROM mcr.microsoft.com/playwright/python:v1.44.0-jammy

# 2. Configuração de Variáveis de Ambiente
# Impede o Python de gerar arquivos .pyc e garante logs em tempo real
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# 3. Diretório de Trabalho dentro do Container
WORKDIR /app

# 4. Instalação das Dependências Python
# Copiamos primeiro só o requirements para aproveitar o cache do Docker
COPY requirements.txt .
RUN pip install --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# 5. Instalação dos Navegadores do Playwright
# Garante que o navegador necessário para o Link Generator esteja lá
RUN playwright install chromium

# 6. Cópia do Código Fonte
# Copia tudo da pasta atual para dentro do /app no container
COPY . .

# 7. Exposição de Portas (Documentação)
# 8501 = Streamlit (Dashboard)
# 8000 = FastAPI (API)
EXPOSE 8501 8000

# 8. Comando Padrão
# Como temos vários scripts, deixamos um comando neutro que mantém o container vivo
# (O comando real você vai definir no docker-compose.yml)
CMD ["tail", "-f", "/dev/null"]