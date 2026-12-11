"""Runner local de teste de carga para validação dos SLOs do ParseApp.

Complementa o script k6 (`script/load/k6_slo.js`) permitindo medir p50, p95, p99,
vazão (req/s) e taxa de bloqueio cross-tenant diretamente contra uma instância
Uvicorn local em ambiente isolado.
"""

from __future__ import annotations

import asyncio
import os
import subprocess
import sys
import time
import uuid
from dataclasses import dataclass
from pathlib import Path

import httpx2 as httpx


@dataclass(frozen=True)
class ResultadoEndpoint:
    """Métricas agregadas de latência e taxa de erro de um endpoint testado."""

    nome: str
    requisicoes: int
    concorrencia: int
    erros: int
    rps: float
    p50_ms: float
    p95_ms: float
    p99_ms: float
    max_ms: float


def _seed_banco_temporario(db_path: Path, secret_key: str) -> tuple[str, str, str]:
    """Cria dois tenants isolados e retorna (token_a, job_a_id, job_b_id)."""
    seed_code = (
        "import os, uuid\n"
        'os.environ["TESTING"] = "1"\n'
        f'os.environ["DATABASE_URL"] = "sqlite:///{db_path}"\n'
        f'os.environ["SECRET_KEY"] = "{secret_key}"\n'
        "from app.database.models import Base\n"
        "from app.database.session import engine, SessionLocal\n"
        "from app.database.repository import (\n"
        "    criar_advogado, criar_cliente, criar_job_extracao,\n"
        "    concluir_job, salvar_contribuicoes,\n"
        ")\n"
        "from app.core.schemas import CnisCompetencia\n"
        "from app.core.security import create_access_token\n"
        "Base.metadata.create_all(bind=engine)\n"
        "with SessionLocal() as db:\n"
        '    adv_a = criar_advogado(db, "Advogado A", "adv_a@slo.com", "SenhaForte123")\n'
        '    adv_b = criar_advogado(db, "Advogado B", "adv_b@slo.com", "SenhaForte123")\n'
        '    cli_a = criar_cliente(db, adv_a.id, "Cliente A")\n'
        '    cli_b = criar_cliente(db, adv_b.id, "Cliente B")\n'
        "    job_a_id = uuid.uuid4()\n"
        "    job_b_id = uuid.uuid4()\n"
        "    criar_job_extracao(\n"
        "        db, job_id=job_a_id, advogado_id=adv_a.id,\n"
        '        cliente_id=cli_a.id, nome_arquivo="a.pdf"\n'
        "    )\n"
        "    criar_job_extracao(\n"
        "        db, job_id=job_b_id, advogado_id=adv_b.id,\n"
        '        cliente_id=cli_b.id, nome_arquivo="b.pdf"\n'
        "    )\n"
        "    salvar_contribuicoes(\n"
        "        db, cli_a.id,\n"
        '        [CnisCompetencia(data_competencia="01/2024", valor=3000.0)], job_a_id\n'
        "    )\n"
        "    salvar_contribuicoes(\n"
        "        db, cli_b.id,\n"
        '        [CnisCompetencia(data_competencia="01/2024", valor=5000.0)], job_b_id\n'
        "    )\n"
        "    concluir_job(db, job_a_id, 1)\n"
        "    concluir_job(db, job_b_id, 1)\n"
        '    token_a = create_access_token({"sub": str(adv_a.id), "email": adv_a.email})\n'
        '    print(f"{token_a}|{job_a_id}|{job_b_id}")\n'
    )
    env = os.environ.copy()
    saida = (
        subprocess.check_output([sys.executable, "-c", seed_code], env=env, text=True)
        .strip()
        .splitlines()[-1]
    )
    token_a, job_a_id, job_b_id = saida.split("|")
    return token_a, job_a_id, job_b_id


async def _medir_endpoint(
    client: httpx.AsyncClient,
    *,
    nome: str,
    url: str,
    status_esperado: int,
    headers: dict[str, str],
    total_reqs: int = 100,
    concorrencia: int = 10,
) -> ResultadoEndpoint:
    """Dispara carga concorrente sobre um endpoint e calcula percentis."""
    sem = asyncio.Semaphore(concorrencia)
    latencias: list[float] = []
    erros = 0

    async def _hit() -> None:
        nonlocal erros
        async with sem:
            t0 = time.perf_counter()
            resp = await client.get(url, headers=headers)
            t1 = time.perf_counter()
            latencias.append((t1 - t0) * 1000.0)
            if resp.status_code != status_esperado:
                erros += 1

    t_inicio = time.perf_counter()
    await asyncio.gather(*(_hit() for _ in range(total_reqs)))
    duracao = time.perf_counter() - t_inicio

    ordenadas = sorted(latencias)
    return ResultadoEndpoint(
        nome=nome,
        requisicoes=total_reqs,
        concorrencia=concorrencia,
        erros=erros,
        rps=round(total_reqs / duracao, 1),
        p50_ms=round(ordenadas[int(0.50 * len(ordenadas)) - 1], 2),
        p95_ms=round(ordenadas[int(0.95 * len(ordenadas)) - 1], 2),
        p99_ms=round(ordenadas[int(0.99 * len(ordenadas)) - 1], 2),
        max_ms=round(max(ordenadas), 2),
    )


async def executar_carga_slo() -> list[ResultadoEndpoint]:
    """Sobe instância Uvicorn local temporária e executa o benchmark de SLOs."""
    db_file = Path(f"/tmp/parseapp_slo_{uuid.uuid4().hex[:8]}.db")
    secret_key = "slo-benchmark-secret-key-local-32bytes"
    token_a, job_a_id, job_b_id = _seed_banco_temporario(db_file, secret_key)

    env = os.environ.copy()
    env["TESTING"] = "1"
    env["TESTING_DISABLE_RATE_LIMIT"] = "1"
    env["DATABASE_URL"] = f"sqlite:///{db_file}"
    env["SECRET_KEY"] = secret_key

    proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "app.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            "8021",
            "--log-level",
            "warning",
        ],
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )

    try:
        async with httpx.AsyncClient(
            base_url="http://127.0.0.1:8021",
            timeout=10.0,
            trust_env=False,
        ) as client:
            pronto = False
            for _ in range(40):
                try:
                    resp = await client.get("/login")
                    if resp.status_code == 200:
                        pronto = True
                        break
                except httpx.HTTPError:
                    await asyncio.sleep(0.25)

            if not pronto:
                raise RuntimeError("Servidor Uvicorn local não iniciou a tempo para o benchmark.")

            headers = {"Cookie": f"access_token={token_a}"}
            resultados = [
                await _medir_endpoint(
                    client,
                    nome="GET /login (Navegação geral - meta <= 300ms)",
                    url="/login",
                    status_esperado=200,
                    headers={},
                ),
                await _medir_endpoint(
                    client,
                    nome="GET /cnis/jobs/{id}/status (Polling próprio - meta <= 300ms)",
                    url=f"/cnis/jobs/{job_a_id}/status",
                    status_esperado=200,
                    headers=headers,
                ),
                await _medir_endpoint(
                    client,
                    nome="GET /cnis/jobs/{outro}/status (Isolamento 404 - meta <= 100ms)",
                    url=f"/cnis/jobs/{job_b_id}/status",
                    status_esperado=404,
                    headers=headers,
                ),
                await _medir_endpoint(
                    client,
                    nome="GET /cnis/jobs/{outro}/csv (Isolamento CSV 404 - meta <= 100ms)",
                    url=f"/cnis/jobs/{job_b_id}/csv",
                    status_esperado=404,
                    headers=headers,
                ),
            ]
            return resultados
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()
        if db_file.exists():
            db_file.unlink()


def main() -> int:
    """Ponto de entrada CLI para exibição dos resultados de carga."""
    resultados = asyncio.run(executar_carga_slo())
    print("RESULTADO DO BENCHMARK DE CARGA (SLO - PARSEAPP)")
    print("-" * 90)
    for r in resultados:
        print(
            f"{r.nome}\n"
            f"  reqs={r.requisicoes} conc={r.concorrencia} erros={r.erros} "
            f"rps={r.rps}/s p50={r.p50_ms}ms p95={r.p95_ms}ms p99={r.p99_ms}ms max={r.max_ms}ms"
        )
    print("-" * 90)
    return 0


if __name__ == "__main__":
    sys.exit(main())
