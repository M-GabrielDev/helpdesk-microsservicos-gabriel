"""Configurações lidas das variáveis de ambiente."""
import logging
import os
import secrets

log = logging.getLogger("helpdesk")

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./helpdesk.db")

# Segredo usado para assinar os tokens JWT. Vem do .env e é igual em todos os serviços.
JWT_SEGREDO = os.environ["JWT_SEGREDO"]  # sem valor, o serviço nem sobe
if len(JWT_SEGREDO) < 32:
    raise RuntimeError("JWT_SEGREDO precisa ter pelo menos 32 caracteres.")

JWT_ALGORITMO = "HS256"
JWT_EMISSOR = "helpdesk-ti"
TOKEN_MINUTOS = int(os.getenv("TOKEN_MINUTOS", "60"))

# Proteção contra tentativas de adivinhar senhas
LOGIN_MAX_FALHAS = int(os.getenv("LOGIN_MAX_FALHAS", "5"))
LOGIN_JANELA_SEGUNDOS = int(os.getenv("LOGIN_JANELA_SEGUNDOS", "300"))

# Tamanho máximo do corpo de uma requisição (em bytes)
TAMANHO_MAXIMO_REQUISICAO = 64 * 1024

DOCS_ATIVA = os.getenv("DOCS", "1") == "1"
