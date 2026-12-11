"""Utilitário pra converter dados em um documento CSV."""

import csv
import io
from typing import TextIO


def convert_dict_into_csv(dados: dict[str, str], arquivo: TextIO | io.StringIO) -> None:
    """Converte um dicionário de competências em linhas formatadas de CSV.

    Args:
        dados: Dicionário contendo mês e valor consolidado.
        arquivo: Buffer ou arquivo de texto para escrita.
    """
    escritor = csv.writer(arquivo, delimiter=";")
    escritor.writerow(["Competência", "Valor Consolidado"])

    for mes, valor in dados.items():
        mes_seguro = f"01/{mes}"
        valor_seguro = valor.replace(".", "")
        escritor.writerow([mes_seguro, valor_seguro])
