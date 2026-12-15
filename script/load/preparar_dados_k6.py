"""Prepara dois tenants isolados no PostgreSQL para executar o teste de carga k6.

Cria (ou reutiliza) dois advogados com schemas dedicados (`tenant_<32_hex>`),
insere um cliente e um job concluído em cada tenant e imprime as variáveis
de ambiente necessárias para executar `script/load/k6_slo.js`.
"""

from __future__ import annotations

import uuid

from sqlalchemy.orm import Session

from app.core.schemas import CnisCompetencia
from app.core.security import create_access_token
from app.database.models import Advogado
from app.database.repository import (
    concluir_job,
    criar_advogado,
    criar_cliente,
    criar_job_extracao,
    obter_advogado_por_email,
    salvar_contribuicoes,
)
from app.database.session import SessionLocal
from app.database.tenancy import ativar_schema_tenant, provisionar_schema_tenant


def _obter_ou_criar_advogado(
    db: Session,
    *,
    nome: str,
    email: str,
    senha: str,
) -> Advogado:
    """Retorna um advogado existente pelo e-mail ou cria um novo com schema."""
    existente = obter_advogado_por_email(db, email)
    if existente is not None:
        if existente.schema_name:
            provisionar_schema_tenant(db, schema_name=existente.schema_name)
        return existente
    return criar_advogado(db, nome=nome, email=email, senha=senha)


def _criar_job_concluido(
    db: Session,
    *,
    advogado: Advogado,
    nome_cliente: str,
    valor_salario: float,
) -> uuid.UUID:
    """Cria cliente, job concluído e uma competência dentro do schema do tenant."""
    ativar_schema_tenant(db, schema_name=advogado.schema_name, advogado_id=advogado.id)
    cliente = criar_cliente(db, advogado_id=advogado.id, nome=nome_cliente)
    job_id = uuid.uuid4()
    criar_job_extracao(
        db,
        job_id=job_id,
        advogado_id=advogado.id,
        cliente_id=cliente.id,
        nome_arquivo=f"cnis_{job_id.hex[:8]}.pdf",
    )
    salvar_contribuicoes(
        db,
        cliente_id=cliente.id,
        lista=[CnisCompetencia(data_competencia="01/2025", valor=valor_salario)],
        job_id=job_id,
    )
    concluir_job(db, job_id, total_competencias=1)
    return job_id


def preparar_massa_k6() -> tuple[str, str, str]:
    """Provisiona Tenant A e Tenant B e retorna `(cookie_a, job_a_id, job_b_id)`.

    Returns:
        Tupla contendo o cabeçalho de cookie do Tenant A e os UUIDs dos jobs
        do Tenant A e do Tenant B.
    """
    with SessionLocal() as db:
        adv_a = _obter_ou_criar_advogado(
            db,
            nome="Tenant A (k6)",
            email="k6_tenant_a@parseapp.local",
            senha="SenhaForteK6TenantA123",
        )
        adv_b = _obter_ou_criar_advogado(
            db,
            nome="Tenant B (k6)",
            email="k6_tenant_b@parseapp.local",
            senha="SenhaForteK6TenantB123",
        )

        job_a = _criar_job_concluido(
            db,
            advogado=adv_a,
            nome_cliente="Segurado Tenant A",
            valor_salario=3500.0,
        )
        job_b = _criar_job_concluido(
            db,
            advogado=adv_b,
            nome_cliente="Segurado Tenant B",
            valor_salario=5200.0,
        )

        token_a = create_access_token({"sub": str(adv_a.id), "email": adv_a.email})
        return f"access_token={token_a}", str(job_a), str(job_b)


if __name__ == "__main__":
    cookie_a, job_a_id, job_b_id = preparar_massa_k6()
    print(f"COOKIE_TENANT_A={cookie_a}")
    print(f"JOB_ID_A={job_a_id}")
    print(f"JOB_ID_B={job_b_id}")
