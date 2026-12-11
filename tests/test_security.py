"""Testes unitários para o módulo de segurança e autenticação JWT."""

from datetime import timedelta

import pytest

from app.core.config import carregar_secret_key
from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


def test_hash_e_verificacao_senha() -> None:
    """Testa geração de hash com bcrypt e validação de senha."""
    # Arrange
    senha_plana = "SegredoAdvogado123"

    # Act
    hash_gerado = hash_password(senha_plana)
    senha_valida = verify_password(senha_plana, hash_gerado)
    senha_invalida = verify_password("SenhaErrada", hash_gerado)

    # Assert
    assert senha_valida is True
    assert senha_invalida is False
    assert hash_gerado != senha_plana


def test_geracao_e_decodificacao_jwt() -> None:
    """Testa a criação de token JWT e extração correta das claims."""
    # Arrange
    dados_usuario = {"sub": "123e4567-e89b-12d3-a456-426614174000", "email": "adv@teste.com"}

    # Act
    token = create_access_token(dados_usuario)
    payload = decode_access_token(token)

    # Assert
    assert payload is not None
    assert payload["sub"] == dados_usuario["sub"]
    assert payload["email"] == dados_usuario["email"]
    assert "exp" in payload


def test_token_expirado_retorna_none() -> None:
    """Testa que tokens com data de expiração no passado retornam None."""
    # Arrange
    dados_usuario = {"sub": "advogado-id"}
    token_expirado = create_access_token(
        dados_usuario,
        expires_delta=timedelta(seconds=-1),
    )

    # Act
    payload = decode_access_token(token_expirado)

    # Assert
    assert payload is None


@pytest.mark.parametrize(
    "env_vars",
    [
        {},
        {"SECRET_KEY": ""},
        {"SECRET_KEY": "   "},
        {"SECRET_KEY": "parseapp-super-secret-key-change-in-production"},
        {"SECRET_KEY": "sua-chave-secreta-super-segura-troque-em-producao"},
    ],
)
def test_carregar_secret_key_recusa_ausente_ou_padrao(env_vars: dict[str, str]) -> None:
    """Garante que a aplicação recuse subir sem SECRET_KEY ou com valor padrão."""
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        carregar_secret_key(env_vars)


def test_carregar_secret_key_aceita_chave_definida() -> None:
    """Garante que uma SECRET_KEY válida é retornada corretamente."""
    chave = carregar_secret_key({"SECRET_KEY": "chave-aleatoria-producao-segura-123"})
    assert chave == "chave-aleatoria-producao-segura-123"
