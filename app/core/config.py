"""Configurações centrais da aplicação."""

import os
from collections.abc import Mapping
from pathlib import Path

from dotenv import load_dotenv

# Carrega variáveis do arquivo .env
load_dotenv()

_SECRET_KEYS_INSEGURAS = frozenset(
    {
        "",
        "parseapp-super-secret-key-change-in-production",
        "sua-chave-secreta-super-segura-troque-em-producao",
    }
)


def carregar_secret_key(environ: Mapping[str, str] | None = None) -> str:
    """Obtém e valida a chave secreta usada na assinatura dos tokens JWT.

    Recusa a inicialização caso a variável ``SECRET_KEY`` esteja ausente,
    vazia ou configurada com valores de exemplo inseguros.

    Args:
        environ: Mapeamento de variáveis de ambiente a consultar. Usa ``os.environ``
            quando omitido.

    Returns:
        Chave secreta validada.

    Raises:
        RuntimeError: Se ``SECRET_KEY`` não estiver definida ou usar valor padrão.
    """
    fonte = os.environ if environ is None else environ
    chave = fonte.get("SECRET_KEY", "").strip()
    if chave in _SECRET_KEYS_INSEGURAS:
        raise RuntimeError(
            "Variável de ambiente SECRET_KEY obrigatória ausente ou com valor padrão inseguro. "
            "Defina uma chave aleatória antes de iniciar a aplicação."
        )
    return chave


BASE_DIR = Path(__file__).resolve().parent.parent.parent

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg://postgres:postgres@localhost:5432/parseapp",
)

SECRET_KEY = carregar_secret_key()
ALGORITHM = os.getenv("ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "1440"))
UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", "/tmp/uploads/parseapp"))
MAX_UPLOAD_SIZE_MB = int(os.getenv("MAX_UPLOAD_SIZE_MB", "20"))
MAX_UPLOAD_SIZE_BYTES = MAX_UPLOAD_SIZE_MB * 1024 * 1024

# Google OAuth 2.0 (OpenID Connect)
GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID", "")
GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET", "")
GOOGLE_REDIRECT_URI = os.getenv(
    "GOOGLE_REDIRECT_URI",
    "http://localhost:8000/auth/google/callback",
)

# Asaas Pagamentos e Assinaturas (API v3)
ASAAS_API_URL = os.getenv("ASAAS_API_URL", "https://sandbox.asaas.com/api/v3")
ASAAS_API_KEY = os.getenv("ASAAS_API_KEY", "")
ASAAS_WEBHOOK_TOKEN = os.getenv("ASAAS_WEBHOOK_TOKEN", "parseapp-asaas-webhook-secret")
MAX_ERROS_VALIDACAO_DIARIO = int(os.getenv("MAX_ERROS_VALIDACAO_DIARIO", "10"))
