"""Validação sobre medições próprias com verdade-terreno.

Matriz de confusão e FPR, FNR e TPR com Wilson, por estrato. Positivo é
o alarme; linha "misto" e linha agregada ficam fora da matriz. O padrão
agrupa por condicao, para IA pura não se misturar com IA editada.

Uso: python3 validacao.py dados/exemplo_medicoes_sinteticas.csv
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

from auditia_core import CONDICOES_HUMANAS, CONDICOES_IA, wilson

AGRUPAMENTO_PADRAO = ["detector", "versao_detector", "idioma", "genero",
                      "faixa_palavras", "condicao"]

AVISO_SEM_CONDICAO = (
    "AVISO: agrupamento sem a coluna condicao. As taxas abaixo misturam "
    "condições diferentes na mesma conta: a TPR junta IA pura com IA "
    "editada e parafraseada, e a FPR junta humano puro com humano "
    "traduzido e polido. Para a leitura por subgrupo, inclua condicao no "
    "--agrupar (é o agrupamento padrão).")


def _taxa_com_ic(k: int, n: int) -> dict:
    if n == 0:
        return {"k": k, "n": n, "taxa": None, "ic": None}
    return {"k": k, "n": n, "taxa": k / n, "ic": wilson(k, n)}


def matriz_confusao(df: pd.DataFrame) -> dict:
    verdade_humano = df["condicao"].isin(CONDICOES_HUMANAS)
    verdade_ia = df["condicao"].isin(CONDICOES_IA)
    alarme = df["alarme"].astype(int) == 1
    # Linha agregada não tem verdade individual: fora da matriz.
    individuais = df.get("n_textos", pd.Series(1, index=df.index)).fillna(1).astype(int) == 1
    vp = int((verdade_ia & alarme & individuais).sum())
    fn = int((verdade_ia & ~alarme & individuais).sum())
    fp = int((verdade_humano & alarme & individuais).sum())
    vn = int((verdade_humano & ~alarme & individuais).sum())
    return {
        "vp": vp, "fn": fn, "fp": fp, "vn": vn,
        "mistos_fora_da_matriz": int(((df["condicao"] == "misto") & individuais).sum()),
        "agregadas_fora_da_matriz": int((~individuais).sum()),
        "fpr": _taxa_com_ic(fp, fp + vn),
        "fnr": _taxa_com_ic(fn, fn + vp),
        "tpr": _taxa_com_ic(vp, vp + fn),
    }


def validar(caminho: str | Path, agrupar: list[str] | None = None) -> list[dict]:
    df = pd.read_csv(caminho, dtype=str, keep_default_na=False)
    for col in ("condicao", "alarme"):
        if col not in df.columns:
            raise ValueError(f"Coluna obrigatória ausente em {caminho}: {col}")
    if "n_textos" in df.columns:
        n_num = pd.to_numeric(df["n_textos"], errors="coerce")
        invalidos_n = (df["n_textos"].str.strip() != "") & n_num.isna()
        if invalidos_n.any():
            raise ValueError("Valores inválidos encontrados na coluna 'n_textos'.")
        df["n_textos"] = n_num.fillna(1).astype(int)
    individuais = (
        df["n_textos"] == 1
        if "n_textos" in df.columns
        else pd.Series(True, index=df.index)
    )
    alarme_num = pd.to_numeric(df["alarme"], errors="coerce")
    invalidos_alarme = individuais & (alarme_num.isna() | ~alarme_num.isin([0, 1]))
    if invalidos_alarme.any():
        linhas_erro = (df.index[invalidos_alarme] + 2).tolist()
        raise ValueError(
            "Coluna 'alarme' precisa ser 0 ou 1 em medições individuais "
            f"(linhas CSV: {linhas_erro[:10]})."
        )
    df["alarme"] = alarme_num.fillna(0).astype(int)
    colunas = [c for c in (agrupar or AGRUPAMENTO_PADRAO) if c in df.columns]
    if "condicao" not in colunas:
        print(AVISO_SEM_CONDICAO)
    resultados = []
    if colunas:
        for chaves, grupo in df.groupby(colunas, dropna=False):
            if not isinstance(chaves, tuple):
                chaves = (chaves,)
            resultados.append({
                "estrato": dict(zip(colunas, chaves)),
                **matriz_confusao(grupo),
            })
    else:
        resultados.append({"estrato": {}, **matriz_confusao(df)})
    _conferencia_sklearn(df, resultados)
    return resultados


def _conferencia_sklearn(df: pd.DataFrame, resultados: list[dict]) -> None:
    try:
        from sklearn.metrics import confusion_matrix
    except ImportError:
        return
    verdade = df["condicao"].apply(
        lambda c: 1 if c in CONDICOES_IA else (0 if c in CONDICOES_HUMANAS else -1))
    individuais = df.get("n_textos", pd.Series(1, index=df.index)).astype(int) == 1
    mascara = (verdade >= 0) & individuais
    if mascara.sum() == 0:
        return
    vn, fp, fn, vp = confusion_matrix(
        verdade[mascara], df.loc[mascara, "alarme"], labels=[0, 1]).ravel()
    total = matriz_confusao(df)
    assert (int(vn), int(fp), int(fn), int(vp)) == (
        total["vn"], total["fp"], total["fn"], total["vp"]), \
        "matriz do scikit-learn diverge da matriz calculada"


def _fmt(taxa: dict) -> str:
    if taxa["taxa"] is None:
        return "sem casos"
    ic = taxa["ic"]
    return (f"{taxa['k']}/{taxa['n']} = {taxa['taxa'] * 100:.1f}% "
            f"(IC 95%: {ic[0] * 100:.1f}% a {ic[1] * 100:.1f}%)").replace(".", ",")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("csv", help="CSV de medições com verdade-terreno")
    parser.add_argument("--agrupar", nargs="*", default=None,
                        help="colunas do estrato (padrão: detector, versão, "
                             "idioma, gênero, faixa de palavras e condição; "
                             "sem condição, as taxas misturam IA pura com "
                             "IA editada e o módulo avisa)")
    args = parser.parse_args(argv)
    for r in validar(args.csv, args.agrupar):
        estrato = ", ".join(f"{k}={v}" for k, v in r["estrato"].items()) or "total"
        print(f"Estrato: {estrato}")
        print(f"  Matriz: VP={r['vp']} FN={r['fn']} FP={r['fp']} VN={r['vn']}"
              f" (mistos fora: {r['mistos_fora_da_matriz']}; "
              f"linhas agregadas fora: {r['agregadas_fora_da_matriz']})")
        print(f"  FPR (falso alarme em textos humanos do estrato): "
              f"{_fmt(r['fpr'])}")
        print(f"  TPR (detecção nos textos de IA do estrato): "
              f"{_fmt(r['tpr'])}")
        print(f"  FNR (IA do estrato não detectada): {_fmt(r['fnr'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
