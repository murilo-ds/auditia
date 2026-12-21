"""Gera exemplo_medicoes_sinteticas.csv: valores inventados, semente fixa,
nunca misturar com a base de literatura. Resumo pt-BR, 300 a 799 palavras:
humano_puro 3/120, ia_pura 108/120, ia_editada 55/100."""

import csv
import hashlib
import random
from pathlib import Path

COLUNAS = [
    "id_medicao", "data_medicao", "detector", "versao_detector", "idioma",
    "genero", "n_palavras", "faixa_palavras", "condicao", "gerador_ia",
    "grupo_declarado", "escore_bruto", "rotulo_detector", "alarme", "fonte",
    "referencia_doi", "nivel_evidencia", "aplicabilidade", "hash_texto",
    "n_textos", "k_alarmes", "observacao",
]

OBS = ("MEDIÇÃO SINTÉTICA de demonstração, valor inventado com semente "
       "fixa. Não descreve detector real e não pode fundamentar decisão. "
       "O hash_texto é fictício, derivado do identificador sintético da "
       "linha, e não corresponde a texto nenhum.")


def gerar() -> list[dict]:
    rng = random.Random(20261214)
    linhas = []

    def adicionar(condicao: str, total: int, alarmes: int, gerador: str) -> None:
        indices_alarme = set(rng.sample(range(total), alarmes))
        for i in range(total):
            alarme = 1 if i in indices_alarme else 0
            if condicao == "humano_puro":
                escore = rng.uniform(52, 74) if alarme else rng.uniform(2, 47)
            elif condicao == "ia_pura":
                escore = rng.uniform(58, 99) if alarme else rng.uniform(8, 49)
            else:  # ia_editada
                escore = rng.uniform(51, 92) if alarme else rng.uniform(5, 49)
            id_medicao = f"SINT-{condicao.upper()}-{i + 1:03d}"
            linhas.append({
                "id_medicao": id_medicao,
                "data_medicao": "2026-12-14",
                "detector": "Detector Exemplo (sintético)",
                "versao_detector": "demo-1.0",
                "idioma": "pt-BR",
                "genero": "resumo_academico",
                "n_palavras": rng.randint(320, 780),
                "faixa_palavras": "300_a_799",
                "condicao": condicao,
                "gerador_ia": gerador,
                "grupo_declarado": "NA",
                "escore_bruto": f"{escore:.1f}",
                "rotulo_detector": "IA" if alarme else "humano",
                "alarme": alarme,
                "fonte": "sintetica",
                "referencia_doi": "",
                "nivel_evidencia": "demonstracao",
                "aplicabilidade": "alta",
                "hash_texto": hashlib.sha256(id_medicao.encode()).hexdigest(),
                "n_textos": 1,
                "k_alarmes": alarme,
                "observacao": OBS,
            })

    adicionar("humano_puro", 120, 3, "")
    adicionar("ia_pura", 120, 108, "gerador fictício da demonstração")
    adicionar("ia_editada", 100, 55, "gerador fictício da demonstração")
    return linhas


if __name__ == "__main__":
    destino = Path(__file__).with_name("exemplo_medicoes_sinteticas.csv")
    linhas = gerar()
    with open(destino, "w", newline="", encoding="utf-8") as f:
        escritor = csv.DictWriter(f, fieldnames=COLUNAS)
        escritor.writeheader()
        escritor.writerows(linhas)
    print(f"{len(linhas)} linhas sintéticas gravadas em {destino}")
