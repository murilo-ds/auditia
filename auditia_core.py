"""Núcleo estatístico do AuditIA. Só biblioteca padrão.

Estima a confiabilidade do alerta em textos comparáveis, nunca a
probabilidade de o texto ser humano ou de IA. Sem estrato aplicável com
n >= N_MINIMO, ou fora de 300 a 1.500 palavras: Indeterminado.
"""

from __future__ import annotations

import csv
import hashlib
import math
import re
import statistics
from dataclasses import dataclass, field
from pathlib import Path

VERSAO_CODIGO = "v1"
# Linha nova em qualquer base exige subir esta versão; ela sai no laudo.
VERSAO_BASE = "v1 de 14/12/2026"
N_MINIMO = 100
# Faixa do MVP, inclusiva. Fora dela: Indeterminado, mesmo com estrato.
MIN_PALAVRAS_MVP = 300
MAX_PALAVRAS_MVP = 1500
Z_95 = 1.959963984540054
CENARIOS_PREVALENCIA = (0.02, 0.10, 0.30)

# Cortes sobre o limite superior U do IC da FPR. São política
# institucional, não fato científico; o laudo mostra a sensibilidade.
LIMITE_BAIXO = 0.01
LIMITE_MODERADO = 0.05

CONDICOES_HUMANAS = ("humano_puro", "humano_traduzido", "humano_polido")
CONDICOES_IA = ("ia_pura", "ia_editada", "ia_parafraseada")

_RE_PALAVRA = re.compile(r"[^\W\d_]+(?:['-][^\W\d_]+)*", re.UNICODE)
_RE_FRASE = re.compile(r"[^.!?…]+[.!?…]*", re.UNICODE)


def tokenizar(texto: str) -> list[str]:
    return [t.lower() for t in _RE_PALAVRA.findall(texto or "")]


def dividir_frases(texto: str) -> list[str]:
    frases = [f.strip() for f in _RE_FRASE.findall(texto or "")]
    return [f for f in frases if tokenizar(f)]


def mtld(tokens: list[str], limiar: float = 0.72) -> float | None:
    """MTLD: trechos médios com TTR acima do limiar. None abaixo de 50 tokens."""
    if len(tokens) < 50:
        return None

    def _fatores(seq: list[str]) -> float:
        fatores = 0.0
        tipos: set[str] = set()
        contador = 0
        for tok in seq:
            tipos.add(tok)
            contador += 1
            if len(tipos) / contador <= limiar:
                fatores += 1.0
                tipos = set()
                contador = 0
        if contador:
            ttr_parcial = len(tipos) / contador
            if ttr_parcial < 1.0:
                fatores += (1.0 - ttr_parcial) / (1.0 - limiar)
        return fatores

    fatores = (_fatores(tokens) + _fatores(list(reversed(tokens)))) / 2.0
    if fatores == 0:
        return float(len(tokens))
    return len(tokens) / fatores


def faixa_de_palavras(n_palavras: int) -> str:
    if n_palavras < 300:
        return "menos_de_300"
    if n_palavras < 800:
        return "300_a_799"
    if n_palavras <= 1500:
        return "800_a_1500"
    if n_palavras < 3000:
        return "1501_a_2999"
    return "3000_ou_mais"


@dataclass
class PerfilTexto:
    n_palavras: int
    n_frases: int
    comprimento_medio_frase: float | None
    desvio_frase: float | None
    ttr: float | None
    mtld: float | None
    faixa_palavras: str
    metodo: str = "regex (biblioteca padrão)"

    def como_dict(self) -> dict:
        return {
            "n_palavras": self.n_palavras,
            "n_frases": self.n_frases,
            "comprimento_medio_frase": self.comprimento_medio_frase,
            "desvio_frase": self.desvio_frase,
            "ttr": self.ttr,
            "mtld": self.mtld,
            "faixa_palavras": self.faixa_palavras,
            "metodo": self.metodo,
        }


def perfil_texto(texto: str, metodo: str = "regex (biblioteca padrão)") -> PerfilTexto:
    tokens = tokenizar(texto)
    frases = dividir_frases(texto)
    tamanhos = [len(tokenizar(f)) for f in frases]
    return PerfilTexto(
        n_palavras=len(tokens),
        n_frases=len(frases),
        comprimento_medio_frase=(statistics.fmean(tamanhos) if tamanhos else None),
        desvio_frase=(statistics.pstdev(tamanhos) if len(tamanhos) > 1 else None),
        ttr=(len(set(tokens)) / len(tokens) if tokens else None),
        mtld=mtld(tokens),
        faixa_palavras=faixa_de_palavras(len(tokens)),
        metodo=metodo,
    )


def hash_texto(texto: str) -> str:
    """SHA-256 do texto com espaços colapsados, para rastrear sem guardar."""
    normalizado = re.sub(r"\s+", " ", (texto or "").strip())
    return hashlib.sha256(normalizado.encode("utf-8")).hexdigest()


def wilson(k: int, n: int, z: float = Z_95) -> tuple[float, float]:
    """Intervalo de Wilson para uma proporção k/n."""
    if n <= 0:
        raise ValueError("n precisa ser positivo")
    if not 0 <= k <= n:
        raise ValueError("k precisa estar entre 0 e n")
    p = k / n
    denominador = 1.0 + z * z / n
    centro = (p + z * z / (2 * n)) / denominador
    margem = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denominador
    lo, hi = centro - margem, centro + margem
    # Evita resíduo de ponto flutuante fora de [0, 1] nos extremos k=0 e k=n.
    return (0.0 if lo < 1e-12 else max(0.0, lo), 1.0 if hi > 1 - 1e-12 else min(1.0, hi))


def taxa(k: int, n: int) -> float | None:
    return (k / n) if n > 0 else None


def vpp(tpr: float, fpr: float, prevalencia: float) -> float | None:
    """VPP = TPR*pi / (TPR*pi + FPR*(1-pi)), pi = prevalência suposta."""
    denominador = tpr * prevalencia + fpr * (1 - prevalencia)
    if denominador <= 0:
        return None
    return tpr * prevalencia / denominador


def nivel_cautela(
    limite_superior_fpr: float | None,
    n: int,
    aplicavel: bool = True,
    n_minimo: int = N_MINIMO,
) -> str:
    """Nível pelo limite superior U do IC da FPR: Baixo até 1%, Moderado
    até 5%, Alto acima. Indeterminado sem estrato aplicável ou n pequeno.
    Alto é cautela com o alerta, não probabilidade de o texto ser humano."""
    if not aplicavel or limite_superior_fpr is None or n < n_minimo:
        return "Indeterminado"
    if limite_superior_fpr <= LIMITE_BAIXO:
        return "Baixo"
    if limite_superior_fpr <= LIMITE_MODERADO:
        return "Moderado"
    return "Alto"


def tabela_sensibilidade(limite_superior_fpr: float | None, n: int,
                         aplicavel: bool = True) -> list[dict]:
    """Nível sob cortes alternativos: os cortes são decisão institucional."""
    pares = [(0.005, 0.03), (0.01, 0.05), (0.02, 0.10)]
    linhas = []
    for lim_baixo, lim_moderado in pares:
        if not aplicavel or limite_superior_fpr is None or n < N_MINIMO:
            nivel = "Indeterminado"
        elif limite_superior_fpr <= lim_baixo:
            nivel = "Baixo"
        elif limite_superior_fpr <= lim_moderado:
            nivel = "Moderado"
        else:
            nivel = "Alto"
        linhas.append({
            "limite_baixo": lim_baixo,
            "limite_moderado": lim_moderado,
            "nivel": nivel,
        })
    return linhas


COLUNAS_BASE = [
    "id_medicao", "data_medicao", "detector", "versao_detector", "idioma",
    "genero", "n_palavras", "faixa_palavras", "condicao", "gerador_ia",
    "grupo_declarado", "escore_bruto", "rotulo_detector", "alarme", "fonte",
    "referencia_doi", "nivel_evidencia", "aplicabilidade", "hash_texto",
    "n_textos", "k_alarmes", "observacao",
]
# n_textos/k_alarmes permitem linha agregada (k em n) sem inventar linhas
# individuais. Linha individual: n_textos=1, k_alarmes=alarme.


COLUNAS_OBRIGATORIAS = ("detector", "idioma", "condicao")


def carregar_base(caminho: str | Path) -> list[dict]:
    with open(caminho, newline="", encoding="utf-8") as f:
        leitor = csv.DictReader(f)
        if leitor.fieldnames is None:
            raise ValueError(f"Arquivo CSV vazio ou sem cabeçalho: {caminho}")
        faltantes = [c for c in COLUNAS_OBRIGATORIAS if c not in leitor.fieldnames]
        if faltantes:
            raise ValueError(
                f"Colunas obrigatórias ausentes em {caminho}: {', '.join(faltantes)}"
            )
        linhas = list(leitor)
    for idx, linha in enumerate(linhas, start=2):
        n_raw = str(linha.get("n_textos") or "").strip()
        k_raw = str(linha.get("k_alarmes") or "").strip()
        alarme_raw = str(linha.get("alarme") or "").strip()
        n = _inteiro_estrito(n_raw, padrao=1, campo="n_textos", linha=idx)
        if k_raw:
            k = _inteiro_estrito(k_raw, padrao=0, campo="k_alarmes", linha=idx)
        elif alarme_raw:
            k = _inteiro_estrito(alarme_raw, padrao=0, campo="alarme", linha=idx)
        else:
            k = 0
        if n < 0:
            raise ValueError(f"Linha {idx}: n_textos negativo ({n}).")
        if not 0 <= k <= n:
            raise ValueError(
                f"Linha {idx}: k_alarmes ({k}) fora do intervalo [0, n_textos={n}]."
            )
        linha["_n"] = n
        linha["_k"] = k
    return linhas


def _inteiro_estrito(valor: str, *, padrao: int, campo: str, linha: int) -> int:
    texto = str(valor or "").strip()
    if texto == "":
        return padrao
    try:
        num = float(texto)
    except ValueError as exc:
        raise ValueError(
            f"Linha {linha}: valor inválido em '{campo}': {valor!r}."
        ) from exc
    if not num.is_integer():
        raise ValueError(
            f"Linha {linha}: valor não inteiro em '{campo}': {valor!r}."
        )
    return int(num)


def _norm(valor) -> str:
    return str(valor or "").strip().lower()


def _norm_detector(valor) -> str:
    """Nome do detector sem maiúsculas nem espaços: "gpt zero",
    "GPTZero" e "gptzero" comparam iguais."""
    return "".join(_norm(valor).split())


@dataclass
class Estrato:
    descricao: str
    nivel_recuo: int
    linhas: list[dict] = field(default_factory=list)

    @property
    def n(self) -> int:
        return sum(l["_n"] for l in self.linhas)

    @property
    def k(self) -> int:
        return sum(l["_k"] for l in self.linhas)

    @property
    def aplicabilidades(self) -> list[str]:
        return sorted({_norm(l.get("aplicabilidade")) for l in self.linhas if l.get("aplicabilidade")})

    @property
    def versoes(self) -> list[str]:
        return sorted({str(l.get("versao_detector") or "").strip() for l in self.linhas})

    @property
    def fontes(self) -> list[str]:
        return sorted({_norm(l.get("fonte")) for l in self.linhas if l.get("fonte")})


def buscar_estrato(
    base: list[dict],
    *,
    detector: str,
    versao_detector: str,
    idioma: str,
    genero: str,
    faixa_palavras: str,
    condicoes: tuple[str, ...],
) -> Estrato | None:
    """Estrato mais específico: 0 exato, 1 sem faixa, 2 sem gênero e faixa
    (só contexto). Nunca cruza idioma nem detector; outra versão conhecida
    não entra, versão não informada entra e bloqueia o nível."""
    base_filtrada = [
        l for l in base
        if _norm_detector(l.get("detector")) == _norm_detector(detector)
        and _norm(l.get("idioma")) == _norm(idioma)
        and _norm(l.get("condicao")) in condicoes
    ]
    candidatas_exatas = [
        l for l in base_filtrada
        if _versao_conhecida(versao_detector)
        and _versao_conhecida(l.get("versao_detector"))
        and _norm(l.get("versao_detector")) == _norm(versao_detector)
    ]
    candidatas = candidatas_exatas if candidatas_exatas else [
        l for l in base_filtrada
        if _versao_compativel(l.get("versao_detector"), versao_detector)
    ]
    if not candidatas:
        return None

    niveis = [
        (0, lambda l: _norm(l.get("genero")) == _norm(genero)
                      and _norm(l.get("faixa_palavras")) == _norm(faixa_palavras),
         "detector, idioma, gênero, faixa de palavras e condição iguais aos do caso"),
        (1, lambda l: _norm(l.get("genero")) == _norm(genero),
         "detector, idioma, gênero e condição iguais; faixa de palavras agregada"),
        (2, lambda l: True,
         "apenas detector, idioma e condição iguais; gênero e faixa agregados (contexto)"),
    ]
    for nivel, filtro, descricao in niveis:
        linhas = [l for l in candidatas if filtro(l)]
        if linhas:
            return Estrato(descricao=descricao, nivel_recuo=nivel, linhas=linhas)
    return None


def _versao_conhecida(versao) -> bool:
    return _norm(versao) not in ("", "nao_informada", "não informada")


def _versao_compativel(versao_linha, versao_caso) -> bool:
    if not _versao_conhecida(versao_linha) or not _versao_conhecida(versao_caso):
        return True  # entra como contexto quando não há versão exata; bloqueia o nível
    return _norm(versao_linha) == _norm(versao_caso)


def existe_outra_versao(
    base: list[dict],
    *,
    detector: str,
    idioma: str,
    condicoes: tuple[str, ...],
    versao_detector: str,
) -> list[str]:
    if not _versao_conhecida(versao_detector):
        return []
    vc = _norm(versao_detector)
    return sorted({
        str(l.get("versao_detector") or "").strip()
        for l in base
        if _norm_detector(l.get("detector")) == _norm_detector(detector)
        and _norm(l.get("idioma")) == _norm(idioma)
        and _norm(l.get("condicao")) in condicoes
        and _versao_conhecida(l.get("versao_detector"))
        and _norm(l.get("versao_detector")) != vc
    })


def _motivo_fora_da_faixa(n_palavras: int | None) -> str | None:
    if n_palavras is None:
        return None
    if n_palavras < MIN_PALAVRAS_MVP or n_palavras > MAX_PALAVRAS_MVP:
        return (f"texto com {n_palavras} palavras, fora da faixa do MVP "
                f"(de {MIN_PALAVRAS_MVP} a {MAX_PALAVRAS_MVP} palavras, "
                "resumo e texto acadêmico curto em português do Brasil); "
                "fora desse domínio o sistema não emite nível")
    return None


def _motivos_indeterminado(estrato: Estrato | None, versao_caso: str,
                           n_palavras: int | None = None,
                           outras_versoes: list[str] | None = None) -> list[str]:
    motivos = []
    fora = _motivo_fora_da_faixa(n_palavras)
    if fora:
        motivos.append(fora)
    if estrato is None:
        if outras_versoes:
            lista = ", ".join(outras_versoes)
            motivos.append(
                f"há medição na base para este detector neste idioma, mas apenas "
                f"para outra versão ({lista}); evidência de versão diferente não "
                "é transportada para este caso")
        else:
            motivos.append(
                "não há nenhuma medição na base para este detector neste "
                "idioma; sem estrato na base, o laudo não calcula nível")
        return motivos
    if estrato.n < N_MINIMO:
        motivos.append(
            f"estrato com n={estrato.n} textos humanos de referência, abaixo do "
            f"mínimo de {N_MINIMO} para emitir nível")
    if estrato.nivel_recuo >= 2:
        motivos.append(
            "só há evidência agregada de outros gêneros ou faixas de extensão; "
            "isso é contexto, não estimativa para este perfil")
    if any(not _versao_conhecida(v) for v in estrato.versoes):
        motivos.append("a versão do detector nas medições da base não foi informada")
    if not _versao_conhecida(versao_caso):
        motivos.append("a versão do detector no caso não foi informada")
    if estrato.aplicabilidades and any(a == "baixa" for a in estrato.aplicabilidades):
        motivos.append(
            "aplicabilidade da evidência a este perfil é baixa "
            "(outra época, outro recorte de textos ou seleção viesada)")
    return motivos


def auditar(
    *,
    texto: str,
    detector: str,
    versao_detector: str,
    data_detector: str,
    escore_reportado: str,
    genero: str,
    idioma: str,
    condicao_declarada: str = "humano_puro",
    base: list[dict],
    nome_base: str,
    base_sintetica: bool = False,
    perfil: PerfilTexto | None = None,
) -> dict:
    """Resultado da auditoria: só hash e perfil agregado, sem guardar o texto."""
    perfil = perfil or perfil_texto(texto)
    estrato_humano = buscar_estrato(
        base, detector=detector, versao_detector=versao_detector,
        idioma=idioma, genero=genero, faixa_palavras=perfil.faixa_palavras,
        condicoes=(condicao_declarada,),
    )
    estrato_ia = buscar_estrato(
        base, detector=detector, versao_detector=versao_detector,
        idioma=idioma, genero=genero, faixa_palavras=perfil.faixa_palavras,
        condicoes=("ia_pura",),
    )

    resultado: dict = {
        "versao_codigo": VERSAO_CODIGO,
        "versao_base": VERSAO_BASE,
        "nome_base": nome_base,
        "base_sintetica": base_sintetica,
        "hash_texto": hash_texto(texto),
        "perfil": perfil.como_dict(),
        "caso": {
            "detector": detector,
            "versao_detector": versao_detector,
            "data_detector": data_detector,
            "escore_reportado": escore_reportado,
            "genero": genero,
            "idioma": idioma,
            "condicao_declarada": condicao_declarada,
        },
    }

    if estrato_humano is None:
        outras_versoes = existe_outra_versao(
            base, detector=detector, idioma=idioma,
            condicoes=(condicao_declarada,), versao_detector=versao_detector,
        )
        resultado.update({
            "estrato": None, "fpr": None, "ic_fpr": None, "nivel": "Indeterminado",
            "motivos_indeterminado": _motivos_indeterminado(
                None, versao_detector, perfil.n_palavras,
                outras_versoes=outras_versoes),
            "cenarios_vpp": [], "tpr": None, "f_condicional": None,
            "sensibilidade": tabela_sensibilidade(None, 0, aplicavel=False),
        })
        return resultado

    n, k = estrato_humano.n, estrato_humano.k
    ic = wilson(k, n) if n > 0 else None
    motivos = _motivos_indeterminado(estrato_humano, versao_detector,
                                     perfil.n_palavras)
    aplicavel = not motivos
    nivel = nivel_cautela(ic[1] if ic else None, n, aplicavel=aplicavel)

    tpr = None
    tpr_info = None
    if estrato_ia is not None and estrato_ia.n > 0 and estrato_ia.nivel_recuo < 2:
        tpr = estrato_ia.k / estrato_ia.n
        tpr_info = {
            "k": estrato_ia.k,
            "n": estrato_ia.n,
            "ic": wilson(estrato_ia.k, estrato_ia.n),
            "descricao_estrato": estrato_ia.descricao,
            "nivel_recuo": estrato_ia.nivel_recuo,
            "recuo_diferente_do_humano": (estrato_ia.nivel_recuo != estrato_humano.nivel_recuo),
            "aplicabilidades": estrato_ia.aplicabilidades,
            "n_abaixo_do_minimo": (estrato_ia.n < N_MINIMO),
        }

    cenarios = []
    fora_da_faixa = _motivo_fora_da_faixa(perfil.n_palavras) is not None
    if tpr is not None and n > 0 and not fora_da_faixa:
        fpr_ponto = k / n
        for pi in CENARIOS_PREVALENCIA:
            cenarios.append({
                "prevalencia": pi,
                "vpp": vpp(tpr, fpr_ponto, pi),
                "vpp_conservador": vpp(tpr, ic[1], pi) if ic else None,
                "prob_alerta_falso": (1 - vpp(tpr, fpr_ponto, pi))
                if vpp(tpr, fpr_ponto, pi) is not None else None,
            })

    resultado.update({
        "estrato": {
            "descricao": estrato_humano.descricao,
            "nivel_recuo": estrato_humano.nivel_recuo,
            "n": n, "k": k,
            "aplicabilidades": estrato_humano.aplicabilidades,
            "versoes_na_base": estrato_humano.versoes,
            "fontes": estrato_humano.fontes,
            "referencias": sorted({str(l.get("referencia_doi") or "").strip()
                                    for l in estrato_humano.linhas if l.get("referencia_doi")}),
            "observacoes": sorted({str(l.get("observacao") or "").strip()
                                    for l in estrato_humano.linhas if l.get("observacao")}),
        },
        "fpr": taxa(k, n),
        "ic_fpr": ic,
        "nivel": nivel,
        "motivos_indeterminado": motivos,
        "tpr": tpr,
        "tpr_info": tpr_info,
        "cenarios_vpp": cenarios,
        "f_condicional": (None if fora_da_faixa else
                          _f_condicional(estrato_humano, escore_reportado)),
        "sensibilidade": tabela_sensibilidade(ic[1] if ic else None, n,
                                              aplicavel=aplicavel),
    })
    return resultado


def _extrair_escore_numerico(escore_reportado: str) -> tuple[float | None, bool]:
    """Escore numérico sem confundir com número de versão ('versão 2 - 82%')."""
    texto = str(escore_reportado or "")
    m_pct = re.search(r"(\d+(?:[.,]\d+)?)\s*%", texto)
    if m_pct:
        return float(m_pct.group(1).replace(",", ".")), True
    limpo = re.sub(r"\b(?:vers[aã]o|v|demo[- ]?)\s*\d+(?:[.,]\d+)*", " ", texto, flags=re.IGNORECASE)
    m = re.search(r"\b\d+(?:[.,]\d+)?\b", limpo)
    if not m:
        return None, False
    return float(m.group(0).replace(",", ".")), False


def _f_condicional(estrato: Estrato, escore_reportado: str) -> dict | None:
    """F(x): humanos de referência com escore >= o do caso. Só com escores
    brutos individuais na base e mesma escala."""
    x, _eh_pct = _extrair_escore_numerico(escore_reportado)
    if x is None:
        return None
    escores = []
    for linha in estrato.linhas:
        if linha["_n"] == 1 and str(linha.get("escore_bruto") or "").strip():
            try:
                escores.append(float(str(linha["escore_bruto"]).replace(",", ".")))
            except ValueError:
                pass
    if len(escores) < 20:
        return None
    # Evita comparar escalas incompatíveis (ex.: escore 0,82 em base 0–100).
    if max(escores) > 1.0 and 0.0 < x <= 1.0 and not _eh_pct:
        return None
    acima = sum(1 for e in escores if e >= x)
    return {"escore_observado": x, "k": acima, "n": len(escores),
            "proporcao": acima / len(escores), "ic": wilson(acima, len(escores))}


def _pct(valor: float | None, casas: int = 1) -> str:
    if valor is None:
        return "não calculado"
    return f"{valor * 100:.{casas}f}%".replace(".", ",")


def gerar_laudo_md(r: dict, data_laudo: str) -> str:
    caso, perfil = r["caso"], r["perfil"]
    generos = {"resumo_academico": "resumo acadêmico",
               "texto_academico_curto": "texto acadêmico curto"}
    condicoes = {"humano_puro": "humano, sem assistência de IA declarada",
                 "humano_traduzido": "humano traduzido",
                 "humano_polido": "humano revisado com assistência declarada"}
    faixas = {"menos_de_300": "menos de 300 palavras",
              "300_a_799": "300 a 799 palavras",
              "800_a_1500": "800 a 1.500 palavras",
              "1501_a_2999": "1.501 a 2.999 palavras",
              "3000_ou_mais": "3.000 palavras ou mais"}
    metodos = {"regex (biblioteca padrão)":
               "expressões regulares (biblioteca padrão do Python)"}
    linhas: list[str] = []
    if r["base_sintetica"]:
        linhas += [
            "# Laudo de auditoria AuditIA - DEMONSTRAÇÃO COM DADOS SINTÉTICOS",
            "",
            "> **Atenção:** este laudo foi gerado com a base de demonstração, "
            "formada por medições inventadas para testar o fluxo. Nenhum número "
            "aqui descreve um detector real e nada aqui pode fundamentar "
            "decisão sobre um estudante.",
            "",
        ]
    else:
        linhas += ["# Laudo de auditoria AuditIA", ""]

    linhas += [
        f"- Data do laudo: {data_laudo}",
        f"- Caso (código de identificação do texto, hash SHA-256, sem "
        f"guardar o texto): "
        f"`{r['hash_texto']}`",
        f"- Base de evidência: {r['nome_base']}",
        f"- Versão da base: {r.get('versao_base', VERSAO_BASE)}",
        f"- Versão do código: {r['versao_codigo']}",
        "",
        "## 1. Resultado reportado pelo detector, como recebido",
        "",
        f"- Detector: {caso['detector']}",
        f"- Versão informada: {caso['versao_detector'] or 'não informada'}",
        f"- Data da consulta ao detector: {caso['data_detector'] or 'não informada'}",
        f"- Escore ou rótulo reportado: {caso['escore_reportado'] or 'não informado'}",
        "",
        "O escore acima é o que o detector entregou. Ele não é probabilidade "
        "de autoria e este laudo não o converte em probabilidade de autoria.",
        "",
        "## 2. Perfil do texto",
        "",
        f"- Gênero declarado: {generos.get(caso['genero'], caso['genero'])}; "
        f"idioma: {'português do Brasil' if caso['idioma'] == 'pt-BR' else caso['idioma']}; "
        f"condição declarada: {condicoes.get(caso['condicao_declarada'], caso['condicao_declarada'])}",
        f"- Extensão: {perfil['n_palavras']} palavras em {perfil['n_frases']} frases "
        f"(faixa de {faixas.get(perfil['faixa_palavras'], perfil['faixa_palavras'])})",
    ]
    if perfil["comprimento_medio_frase"] is not None:
        linhas.append(
            f"- Comprimento médio da frase: {perfil['comprimento_medio_frase']:.1f} "
            f"palavras (desvio-padrão {perfil['desvio_frase']:.1f})".replace(".", ",")
            if perfil["desvio_frase"] is not None else
            f"- Comprimento médio da frase: {perfil['comprimento_medio_frase']:.1f} palavras".replace(".", ","))
    if perfil["mtld"] is not None:
        linhas.append(f"- Diversidade lexical (MTLD): {perfil['mtld']:.1f}".replace(".", ","))
    elif perfil["ttr"] is not None:
        linhas.append(f"- Diversidade lexical (TTR, texto curto para MTLD): "
                      f"{perfil['ttr']:.2f}".replace(".", ","))
    linhas += [
        f"- Método do perfil: {metodos.get(perfil['metodo'], perfil['metodo'])}",
        "",
        "O perfil serve apenas para localizar o texto num estrato da base "
        "(grupo de textos comparáveis) e "
        "avisar quando ele está fora do domínio dela. Perfil não é veredito: "
        "texto formal e previsível também é escrito por pessoas.",
        "",
        "## 3. Evidência em textos comparáveis",
        "",
    ]

    estrato = r.get("estrato")
    if estrato is None:
        linhas.append("Não há medição na base para este detector neste idioma.")
    else:
        ic = r["ic_fpr"]
        linhas += [
            f"- Estrato usado: {estrato['descricao']}",
        ]
        if estrato["nivel_recuo"] == 1:
            linhas.append(
                "- Recuo aplicado: o estrato exato, com a faixa de palavras "
                "do caso, não tinha medição na base, então a evidência "
                "agrega as faixas de extensão do mesmo detector, idioma, "
                "gênero e condição. O recuo de nível 1 é definido por "
                "escrito na regra de cálculo e declarado aqui; recuo além "
                "disso, agregando também o gênero, é só contexto e não "
                "gera nível.")
        linhas += [
            f"- Textos humanos de referência marcados pelo detector: "
            f"{estrato['k']} de {estrato['n']} "
            f"({_pct(r['fpr'])}; margem de incerteza de 95%: "
            f"{_pct(ic[0])} a {_pct(ic[1])})",
            f"- Aplicabilidade a este perfil: "
            f"{', '.join(estrato['aplicabilidades']) or 'não registrada'}",
            f"- Versões do detector nas medições: "
            f"{', '.join('não informada' if v in ('nao_informada', 'não informada') else v for v in estrato['versoes_na_base'] if v) or 'não informada'}",
        ]
        for obs in estrato["observacoes"]:
            linhas.append(f"- Observação da base: {obs}")
        for ref in estrato["referencias"]:
            linhas.append(f"- Referência: https://doi.org/{ref}")
    if r.get("f_condicional"):
        f = r["f_condicional"]
        linhas.append(
            f"- Comparação com o resultado deste caso: entre os textos "
            f"humanos de referência com escore bruto guardado, {f['k']} de "
            f"{f['n']} tiveram escore maior ou igual ao observado "
            f"({_pct(f['proporcao'])}; margem de incerteza de 95%: "
            f"{_pct(f['ic'][0])} a "
            f"{_pct(f['ic'][1])}). É a frequência de escores tão altos quanto "
            "este entre textos humanos comparáveis, não a probabilidade de "
            "este texto ser humano. Esta comparação usa o resultado "
            "específico do caso; o nível de cautela usa a taxa de falso "
            "alarme no limiar de alarme definido na base.")

    linhas += ["", "## 4. Nível de cautela com o alerta", "",
               f"**{r['nivel']}**", ""]
    leitura = {
        "Indeterminado": "Sem base suficiente para avaliar este alerta. Ele não "
                         "deve ser usado como indício contra o estudante.",
        "Baixo": "Alertas espúrios foram raros em textos deste perfil nas "
                 "medições da base. Ainda assim, o alerta é apenas indício, "
                 "nunca prova.",
        "Moderado": "Há chance relevante de alerta espúrio neste perfil. "
                    "Exigir evidência independente antes de qualquer medida.",
        "Alto": "O alerta é pouco confiável neste perfil e não deve "
                "fundamentar nenhuma medida contra o estudante.",
    }
    linhas.append(leitura[r["nivel"]])
    for motivo in r["motivos_indeterminado"]:
        linhas.append(f"- Motivo: {motivo}.")
    linhas += [
        "",
        "O nível sai do limite superior do intervalo de confiança da taxa de "
        "falso alarme no estrato (Baixo até 1%, Moderado até 5%, Alto acima "
        "de 5%, sempre com pelo menos "
        f"{N_MINIMO} textos de referência). Esses cortes são decisão "
        "institucional, não fato científico. Sensibilidade:",
        "",
        "| Limite Baixo | Limite Moderado | Nível resultante |",
        "| --- | --- | --- |",
    ]
    for s in r["sensibilidade"]:
        linhas.append(f"| {_pct(s['limite_baixo'])} | {_pct(s['limite_moderado'])} "
                      f"| {s['nivel']} |")

    linhas += ["", "## 5. Cenários de valor preditivo", ""]
    if r["cenarios_vpp"]:
        t = r["tpr_info"]
        linhas += [
            f"Taxa de detecção em textos de IA pura comparáveis: {t['k']} de "
            f"{t['n']} ({_pct(r['tpr'])}; margem de incerteza de 95%: "
            f"{_pct(t['ic'][0])} a "
            f"{_pct(t['ic'][1])}). Combinando com a taxa de falso alarme do "
            "estrato, o valor preditivo do alerta depende de quantos textos "
            "avaliados são de fato de IA, que ninguém conhece "
            "numa turma concreta. Por isso, cenários:",
            "",
            "| Se esta parcela dos textos fosse de IA | Alertas que seriam "
            "verdadeiros | Alertas que recairiam sobre humanos | Alertas "
            "verdadeiros usando o limite superior do falso alarme |",
            "| --- | --- | --- | --- |",
        ]
        for c in r["cenarios_vpp"]:
            linhas.append(
                f"| {_pct(c['prevalencia'], 0)} | {_pct(c['vpp'])} | "
                f"{_pct(c['prob_alerta_falso'])} | {_pct(c['vpp_conservador'])} |")
        linhas += [
            "",
            "Leitura: mesmo com detector razoável, se poucos trabalhos forem "
            "de IA, uma fatia grande dos alertas recai sobre quem escreveu o "
            "próprio texto. A última coluna usa o limite superior da taxa "
            "de falso alarme com a taxa de detecção medida. Cenário não é "
            "estimativa da turma.",
        ]
        if t.get("recuo_diferente_do_humano"):
            linhas.append(
                "- Aviso: o grupo de textos de IA pura usou nível de recuo "
                "diferente do estrato de textos humanos.")
        if t.get("n_abaixo_do_minimo"):
            linhas.append(
                f"- Aviso: o grupo de textos de IA pura tem {t['n']} textos, abaixo "
                f"do mínimo de {N_MINIMO} textos.")
        if any(a == "baixa" for a in (t.get("aplicabilidades") or [])):
            linhas.append(
                "- Aviso: parte ou toda a evidência de IA pura tem "
                "aplicabilidade baixa.")
    else:
        if _motivo_fora_da_faixa(perfil["n_palavras"]):
            linhas.append(
                "Não calculado: o texto está fora da faixa de extensão do "
                "MVP, então nenhum cenário é apresentado como se valesse "
                "para ele.")
        else:
            linhas.append(
                "Não calculado: sem taxa de detecção de textos de IA "
                "comparáveis na base para este detector e este perfil, não "
                "há como estimar quantos alertas seriam verdadeiros. "
                "Inventar esse número produziria um resultado sem lastro.")

    linhas += [
        "",
        "## 6. O que este laudo não diz",
        "",
        "- Não afirma que o texto é humano e não afirma que o texto é de IA.",
        "- Não prova autoria, não prova fraude e não substitui o processo de "
        "avaliação nem o contraditório.",
        "- Não vale para outro detector, outra versão, outro idioma ou outro "
        "gênero de texto.",
        "- Nível Baixo não é culpa e nível Alto não é inocência: o nível fala "
        "da confiabilidade do alerta, não do estudante.",
        "",
        "## 7. Encaminhamento sugerido, não punitivo",
        "",
        "1. Conversar com o estudante sobre o processo de escrita, sem tratar "
        "o alerta como acusação.",
        "2. Pedir rascunhos, histórico de versões e fontes consultadas.",
        "3. Verificação oral focada em compreensão do conteúdo, não em "
        "memorização.",
        "4. Procurar evidência independente e verificável, por exemplo "
        "referências inexistentes ou coincidências conferíveis.",
        "5. Se a única evidência for o escore do detector, não aplicar "
        "sanção com base nele.",
        "",
        "## 8. Privacidade e rastreabilidade",
        "",
        "O texto foi processado em memória e não foi guardado por este "
        "sistema. O laudo guarda apenas o código de identificação do texto "
        "(hash SHA-256), o perfil agregado e "
        "os metadados do caso. Texto de estudante é dado pessoal: tratar "
        "conforme a LGPD, com finalidade definida e acesso restrito.",
        "",
    ]
    return "\n".join(linhas)
