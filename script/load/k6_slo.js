import http from "k6/http";
import { check, sleep } from "k6";
import { Rate, Trend } from "k6/metrics";

/**
 * Teste de Carga e Validacao de SLOs - ParseApp
 *
 * Metas herdadas do Checkpoint 1 (Secao 1.4):
 * - Navegacao geral e polling de status: p95 <= 300 ms
 * - Barreira de isolamento cross-tenant (HTTP 404): p95 <= 100 ms (0% vazamento)
 * - Taxa de erros 5xx / falhas inesperadas: < 0.5% (SLO 99.5%)
 *
 * Uso:
 *   BASE_URL=http://localhost:8000 \
 *   COOKIE_TENANT_A="access_token=..." \
 *   JOB_ID_A="..." \
 *   JOB_ID_B="..." \
 *   k6 run script/load/k6_slo.js
 */

const latenciaNavegacao = new Trend("latencia_navegacao_ms", true);
const latenciaIsolamento = new Trend("latencia_isolamento_404_ms", true);
const taxaVazamentoTenant = new Rate("taxa_vazamento_tenant");

export const options = {
  stages: [
    { duration: "10s", target: 5 },
    { duration: "30s", target: 10 },
    { duration: "10s", target: 0 },
  ],
  thresholds: {
    latencia_navegacao_ms: ["p(95)<300"],
    latencia_isolamento_404_ms: ["p(95)<100"],
    taxa_vazamento_tenant: ["rate==0"],
    http_req_failed: ["rate<0.005"],
  },
};

const BASE_URL = __ENV.BASE_URL || "http://localhost:8000";
const COOKIE_TENANT_A = __ENV.COOKIE_TENANT_A || "";
const JOB_ID_A = __ENV.JOB_ID_A || "";
const JOB_ID_B = __ENV.JOB_ID_B || "";

export default function () {
  // 1. Navegacao geral (GET /login) - Meta p95 <= 300 ms
  const resLogin = http.get(`${BASE_URL}/login`, {
    tags: { nome: "navegacao_login" },
  });
  latenciaNavegacao.add(resLogin.timings.duration);
  check(resLogin, {
    "GET /login retorna 200": (r) => r.status === 200,
  });

  if (COOKIE_TENANT_A && JOB_ID_A) {
    const params = {
      headers: { Cookie: COOKIE_TENANT_A },
      tags: { nome: "polling_status_proprio" },
    };

    // 2. Polling de status do proprio tenant - Meta p95 <= 300 ms
    const resStatus = http.get(`${BASE_URL}/cnis/jobs/${JOB_ID_A}/status`, params);
    latenciaNavegacao.add(resStatus.timings.duration);
    check(resStatus, {
      "Polling proprio retorna 200": (r) => r.status === 200,
    });
  }

  if (COOKIE_TENANT_A && JOB_ID_B) {
    // 3. Vetor de isolamento cross-tenant (status e CSV) - Meta p95 <= 100 ms e HTTP 404
    const resIsoStatus = http.get(`${BASE_URL}/cnis/jobs/${JOB_ID_B}/status`, {
      headers: { Cookie: COOKIE_TENANT_A },
      responseCallback: http.expectedStatuses(404),
      tags: { nome: "isolamento_cross_tenant_status" },
    });
    latenciaIsolamento.add(resIsoStatus.timings.duration);
    const bloqueadoStatus = resIsoStatus.status === 404;
    taxaVazamentoTenant.add(!bloqueadoStatus);
    check(resIsoStatus, {
      "Cross-tenant /status bloqueado com 404": () => bloqueadoStatus,
    });

    const resIsoCsv = http.get(`${BASE_URL}/cnis/jobs/${JOB_ID_B}/csv`, {
      headers: { Cookie: COOKIE_TENANT_A },
      responseCallback: http.expectedStatuses(404),
      tags: { nome: "isolamento_cross_tenant_csv" },
    });
    latenciaIsolamento.add(resIsoCsv.timings.duration);
    const bloqueadoCsv = resIsoCsv.status === 404;
    taxaVazamentoTenant.add(!bloqueadoCsv);
    check(resIsoCsv, {
      "Cross-tenant /csv bloqueado com 404": () => bloqueadoCsv,
    });
  }

  sleep(0.2);
}
