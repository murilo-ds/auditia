"""Interface Streamlit do AuditIA. Rodar: streamlit run app.py

Escopo: pt-BR, resumo ou texto acadêmico curto, 300 a 1.500 palavras.
O texto fica em memória; o laudo guarda hash, perfil e metadados.
"""

from __future__ import annotations

import datetime
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

from auditia_core import (
    MAX_PALAVRAS_MVP, MIN_PALAVRAS_MVP, VERSAO_BASE, VERSAO_CODIGO,
    PerfilTexto, auditar, carregar_base, faixa_de_palavras, gerar_laudo_md,
    mtld, perfil_texto, tokenizar, vpp,
)

RAIZ = Path(__file__).resolve().parent
BASE_LITERATURA = RAIZ / "dados" / "base_evidencia.csv"
BASE_SINTETICA = RAIZ / "dados" / "exemplo_medicoes_sinteticas.csv"

# Valores internos iguais aos das bases. Idioma e gênero fora do escopo
# (en, redacao_enem) só existem nas linhas da literatura, como contexto.
GENEROS = [("resumo_academico", "Resumo acadêmico"),
           ("texto_academico_curto", "Texto acadêmico curto")]
IDIOMAS = [("pt-BR", "Português do Brasil (pt-BR)")]
FAIXAS = {"menos_de_300": "menos de 300 palavras",
          "300_a_799": "300 a 799 palavras",
          "800_a_1500": "800 a 1.500 palavras",
          "1501_a_2999": "1.501 a 2.999 palavras",
          "3000_ou_mais": "3.000 palavras ou mais"}
CONDICOES = [("humano_puro", "Humano, sem assistência de IA declarada"),
             ("humano_traduzido", "Humano traduzido"),
             ("humano_polido", "Humano revisado com assistência declarada")]

PADRAO_POR_BASE = {
    False: ("GPTZero", "não informada"),
    True: ("Detector Exemplo (sintético)", "demo-1.0"),
}


@st.cache_resource(show_spinner=False)
def _carregar_modelo_spacy():
    import spacy
    return spacy.load("pt_core_news_sm")


def perfil_com_spacy(texto: str) -> PerfilTexto | None:
    """Perfil com spaCy; None sem o modelo, e o app cai para regex."""
    try:
        nlp = _carregar_modelo_spacy()
    except Exception:
        return None
    doc = nlp(texto)
    tokens = [t.text.lower() for t in doc if t.is_alpha]
    frases = list(doc.sents)
    tamanhos = [sum(1 for t in f if t.is_alpha) for f in frases]
    tamanhos = [t for t in tamanhos if t > 0]
    import statistics
    return PerfilTexto(
        n_palavras=len(tokens),
        n_frases=len(tamanhos),
        comprimento_medio_frase=statistics.fmean(tamanhos) if tamanhos else None,
        desvio_frase=statistics.pstdev(tamanhos) if len(tamanhos) > 1 else None,
        ttr=(len(set(tokens)) / len(tokens)) if tokens else None,
        mtld=mtld(tokens),
        faixa_palavras=faixa_de_palavras(len(tokens)),
        metodo="spaCy pt_core_news_sm",
    )


def grafico_fpr(resultado: dict):
    estrato, ic = resultado.get("estrato"), resultado.get("ic_fpr")
    if not estrato or not ic or resultado.get("fpr") is None:
        return None
    fig, ax = plt.subplots(figsize=(6, 2.9))
    taxa_pct = resultado["fpr"] * 100
    ax.barh(["Falso alarme em textos\nhumanos comparáveis"], [taxa_pct],
            color="#49565A", height=0.45)
    ax.errorbar([taxa_pct], [0],
                xerr=[[max(0.0, taxa_pct - ic[0] * 100)], [max(0.0, ic[1] * 100 - taxa_pct)]],
                fmt="none", ecolor="#111111", capsize=5, linewidth=1.5)
    for limite, rotulo in [(1, "1%"), (5, "5%")]:
        ax.axvline(limite, color="#999999", linestyle="--", linewidth=1)
        ax.text(limite, 0.42, rotulo, ha="center", fontsize=8, color="#555555")
    ax.set_xlabel(f"% de textos humanos marcados\n"
                  f"({estrato['k']} de {estrato['n']}; "
                  f"barra de erro: margem de incerteza de 95%)")
    ax.set_xlim(0, max(10, ic[1] * 100 * 1.25))
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    return fig


def grafico_vpp(resultado: dict):
    """VPP por prevalência suposta, cenários de 2%, 10% e 30% marcados."""
    cenarios = resultado.get("cenarios_vpp") or []
    tpr = resultado.get("tpr")
    fpr = resultado.get("fpr")
    ic = resultado.get("ic_fpr")
    if not cenarios or tpr is None or fpr is None or ic is None:
        return None
    fig, ax = plt.subplots(figsize=(6, 3.2))
    grade = [i / 200 for i in range(1, 101)]  # 0,5% a 50%
    xs_grade = [p * 100 for p in grade]
    ys_ponto = [(vpp(tpr, fpr, p) or 0.0) * 100 for p in grade]
    ys_cons = [(vpp(tpr, ic[1], p) or 0.0) * 100 for p in grade]
    ax.plot(xs_grade, ys_ponto, color="#49565A", linewidth=1.8,
            label="Com a taxa de falso alarme medida")
    ax.plot(xs_grade, ys_cons, linestyle="--", color="#999999", linewidth=1.4,
            label="Com o limite superior da taxa de falso alarme")
    xs = [c["prevalencia"] * 100 for c in cenarios]
    ys = [c["vpp"] * 100 for c in cenarios]
    ys_c = [c["vpp_conservador"] * 100 for c in cenarios]
    ax.scatter(xs, ys, color="#49565A", zorder=4)
    ax.scatter(xs, ys_c, color="#777777", marker="s", zorder=4)
    for x_pt, y_pt in zip(xs, ys):
        ax.annotate(f"{y_pt:.0f}%", (x_pt, y_pt), textcoords="offset points",
                    xytext=(6, -10), fontsize=8, color="#333333")
    ax.set_xlabel("Se, entre os textos avaliados, esta parcela fosse de IA (%)")
    ax.set_ylabel("Alertas que seriam verdadeiros (%)")
    ax.set_xlim(0, 50)
    ax.set_ylim(0, 100)
    ax.grid(alpha=0.25)
    ax.legend(fontsize=8, frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    return fig


def _norm_nome(valor) -> str:
    return "".join(str(valor or "").strip().lower().split())


def _versoes_na_base(base: list[dict], detector: str) -> list[str]:
    """Versões do detector na base; ausente vira a opção "não informada"."""
    versoes = []
    for linha in base:
        if _norm_nome(linha.get("detector")) != _norm_nome(detector):
            continue
        versao = str(linha.get("versao_detector") or "").strip()
        if versao.lower() in ("", "nao_informada", "não informada"):
            continue
        if versao not in versoes:
            versoes.append(versao)
    return versoes


def _escolha_da_versao(valor, opcoes: list[str]) -> str:
    if valor in opcoes:
        return valor
    if str(valor or "").strip().lower() in ("", "nao_informada",
                                             "não informada"):
        return "não informada"
    return "Outra"


def _sincronizar_detector_com_a_base(sintetica: bool) -> None:
    """Ao trocar a base, detector e versão vão ao padrão da nova base,
    mas só se ainda estiverem no padrão da anterior: edição manual fica."""
    padrao_atual = PADRAO_POR_BASE[sintetica]
    base_anterior = st.session_state.get("_base_anterior")
    if base_anterior is not None and base_anterior != sintetica:
        padrao_anterior = PADRAO_POR_BASE[base_anterior]
        if st.session_state.get("detector") in (None, padrao_anterior[0]):
            st.session_state["detector"] = padrao_atual[0]
        if st.session_state.get("versao_detector") in (None, padrao_anterior[1]):
            st.session_state["versao_detector"] = padrao_atual[1]
    st.session_state["_base_anterior"] = sintetica
    st.session_state.setdefault("detector", padrao_atual[0])
    st.session_state.setdefault("versao_detector", padrao_atual[1])


def main() -> None:
    st.set_page_config(page_title="AuditIA", layout="centered")
    st.title("AuditIA")
    st.caption(
        "Auditoria estatística de alertas de detectores de IA. Eixo "
        "Educação e Inclusão Digital (ODS 4 e ODS 16, Objetivos de "
        "Desenvolvimento Sustentável). O AuditIA não diz "
        "quem escreveu o texto: ele mede, com incerteza explícita, quanto "
        "um alerta daquele detector merece confiança em textos comparáveis, "
        "e responde Indeterminado quando a evidência não existe.")
    st.info(
        "Privacidade: o texto é processado em memória nesta sessão e não é "
        "gravado. O laudo guarda só um código de identificação do texto "
        "(hash SHA-256), o perfil "
        "agregado e os metadados do caso (LGPD: finalidade, minimização e "
        "acesso restrito).")
    with st.expander("Como o protótipo foi construído"):
        st.caption(
            "Núcleo em Python com biblioteca padrão; pandas na interface "
            "e no módulo de validação; spaCy no perfil do texto quando o "
            "modelo pt_core_news_sm está disponível, com alternativa por "
            "expressões regulares registrada no laudo quando não está; "
            "matplotlib nos gráficos; scikit-learn como conferência "
            "opcional no módulo de validação; base de evidência em CSV "
            "versionado; SQLite como evolução planejada. Escopo do MVP: "
            "português do Brasil, resumo acadêmico ou texto acadêmico "
            f"curto, de {MIN_PALAVRAS_MVP} a 1.500 palavras.")
    escolha_base = st.radio(
        "Base de evidência",
        ["Literatura (linhas rastreáveis)",
         "Demonstração com dados sintéticos"],
        key="base_escolhida",
        help="A base da literatura é a base real do MVP. A base sintética "
             "existe só para demonstrar o fluxo completo com nível calculado; "
             "os números dela são inventados.")
    sintetica = escolha_base.startswith("Demonstração")
    _sincronizar_detector_com_a_base(sintetica)
    st.caption(
        "Ao trocar a base, detector e versão acompanham a base escolhida "
        "(literatura: GPTZero, versão não informada; demonstração "
        "sintética: Detector Exemplo (sintético), demo-1.0), salvo se você "
        "já tiver editado esses campos manualmente. Confira os campos "
        "antes de gerar o laudo.")
    if sintetica:
        st.warning(
            "DEMONSTRAÇÃO COM DADOS SINTÉTICOS: detector, medições e taxas "
            "são inventados para testar o fluxo. Nada aqui descreve um "
            "detector real nem pode fundamentar decisão sobre um estudante.")
    caminho_base = BASE_SINTETICA if sintetica else BASE_LITERATURA
    base = carregar_base(caminho_base)
    with st.expander("Ver a base de evidência em uso"):
        st.caption(f"Arquivo: dados/{caminho_base.name}; versão da base: "
                   f"{VERSAO_BASE}; versão do código: {VERSAO_CODIGO}.")
        st.dataframe(pd.read_csv(caminho_base, dtype=str).fillna(""))

    st.subheader("1. Texto e resultado do detector")
    arquivo = st.file_uploader("Enviar arquivo .txt", type=["txt"])
    if arquivo is not None:
        id_arquivo = (arquivo.name, arquivo.size)
        if st.session_state.get("_ultimo_arquivo") != id_arquivo:
            st.session_state["texto_caso"] = arquivo.read().decode("utf-8", errors="replace")
            st.session_state["_ultimo_arquivo"] = id_arquivo
    st.session_state.setdefault("texto_caso", "")
    texto = st.text_area(
        "Texto avaliado (colar aqui ou enviar o .txt acima)",
        key="texto_caso", height=220,
        help="Para a demonstração, usar o conteúdo de texto_exemplo.txt, "
             "que é fictício.")
    if texto.strip():
        n_rapido = len(tokenizar(texto))
        st.caption(
            f"Extensão atual: {n_rapido} palavras, contagem rápida por "
            f"expressões regulares. Faixa do MVP: de {MIN_PALAVRAS_MVP} a "
            "1.500 palavras. A contagem final e o método usado ficam "
            "registrados no laudo.")
        if n_rapido < MIN_PALAVRAS_MVP or n_rapido > MAX_PALAVRAS_MVP:
            st.warning(
                f"Fora do domínio do MVP: texto com {n_rapido} palavras, "
                f"fora da faixa de {MIN_PALAVRAS_MVP} a "
                "1.500 palavras. O laudo sairá Indeterminado "
                "com esse motivo explícito, mesmo com a base de "
                "demonstração sintética.")

    col1, col2 = st.columns(2)
    with col1:
        detectores_base = list(dict.fromkeys(
            str(linha.get("detector") or "").strip()
            for linha in base if str(linha.get("detector") or "").strip()))
        opcoes_detector = detectores_base + ["Outro"]
        if st.session_state.get("detector") not in opcoes_detector:
            # Valor fora da base em uso (edição manual ou troca de base):
            # preserva o texto na opção Outro em vez de descartar.
            if st.session_state.get("detector"):
                st.session_state["detector_outro"] = \
                    st.session_state["detector"]
            st.session_state["detector"] = "Outro"
        escolha_detector = st.selectbox(
            "Detector que emitiu o alerta", opcoes_detector, key="detector",
            help="Lista com os detectores presentes na base de evidência "
                 "em uso. Se o detector do caso não estiver na base, "
                 "escolha Outro e escreva o nome; sem estrato (grupo de "
                 "textos comparáveis na base), o nível é Indeterminado.")
        if escolha_detector == "Outro":
            detector = st.text_input(
                "Nome do detector", key="detector_outro",
                help="Nome como a ferramenta se apresenta. Maiúsculas e "
                     "espaços não importam na comparação com a base.")
        else:
            detector = escolha_detector
        opcoes_versao = (_versoes_na_base(base, detector)
                         + ["não informada", "Outra"])
        contexto_versao = (sintetica, _norm_nome(detector))
        if (st.session_state.get("_contexto_versao") != contexto_versao
                or st.session_state.get("versao_escolha")
                not in opcoes_versao):
            escolha = _escolha_da_versao(
                st.session_state.get("versao_detector"), opcoes_versao)
            st.session_state["versao_escolha"] = escolha
            if escolha == "Outra":
                st.session_state["versao_outra"] = \
                    st.session_state.get("versao_detector") or ""
            st.session_state["_contexto_versao"] = contexto_versao
        escolha_versao = st.selectbox(
            "Versão do detector", opcoes_versao, key="versao_escolha",
            help="Escolha a versão que a ferramenta mostrava quando deu o "
                 "alerta. A lista traz as versões que estão na base de "
                 "evidência para este detector. Se você não sabe a versão, "
                 "deixe \"não informada\": sem versão, o laudo sai "
                 "Indeterminado, porque o detector muda com o tempo e "
                 "medição de outra versão não vale para este caso. Se a "
                 "versão do caso não estiver na lista, escolha Outra e "
                 "escreva.")
        if escolha_versao == "Outra":
            versao = st.text_input(
                "Versão do detector no caso", key="versao_outra",
                help="Escreva a versão como a ferramenta apresenta. Sem "
                     "medição dessa versão na base, o laudo sai "
                     "Indeterminado.")
        else:
            versao = escolha_versao
        st.session_state["versao_detector"] = versao
        data_detector = st.date_input(
            "Data da consulta ao detector", value=datetime.date.today(),
            help="O dia em que a ferramenta de detecção foi consultada.")
        escore = st.text_input(
            "Resultado que o detector deu", value="82% IA",
            help="O valor que a ferramenta de detecção entregou para este "
                 "texto, por exemplo 82% IA. O campo já vem com um exemplo "
                 "preenchido: troque pelo resultado do caso. O AuditIA não "
                 "detecta nada, ele audita se esse resultado merece "
                 "confiança.")
    with col2:
        genero = st.selectbox(
            "Gênero do texto", [valor for valor, _ in GENEROS],
            format_func=dict(GENEROS).get,
            help="Escopo do MVP: resumo acadêmico ou texto acadêmico curto. "
                 "Outros gêneros existem só nas linhas da base de "
                 "literatura, como contexto.")
        idioma = st.selectbox(
            "Idioma", [valor for valor, _ in IDIOMAS],
            format_func=dict(IDIOMAS).get,
            help="Escopo do MVP: português do Brasil. Outros idiomas "
                 "existem só nas linhas da base de literatura, como "
                 "contexto, e nunca entram no cálculo para texto em "
                 "português.")
        condicao = st.selectbox(
            "Condição declarada do texto", [valor for valor, _ in CONDICOES],
            format_func=dict(CONDICOES).get,
            help="Declarada pela instituição ou pelo estudante, nunca "
                 "inferida do texto.")
        usar_spacy = st.checkbox(
            "Usar análise linguística (spaCy), se instalada", value=True,
            help="Recurso opcional que mede frases e palavras do texto. "
                 "Sem ele, a medição usa expressões regulares e o laudo "
                 "registra o método. O resultado da auditoria não depende "
                 "deste recurso.")

    if not st.button("Gerar laudo de auditoria", type="primary"):
        return
    if not texto.strip():
        st.error("Cole o texto ou envie um arquivo .txt antes de gerar o laudo.")
        return
    if not str(detector or "").strip():
        st.error("Escreva o nome do detector antes de gerar o laudo.")
        return
    if not escore.strip():
        st.error("Escreva o resultado que o detector deu antes de gerar "
                 "o laudo.")
        return

    perfil = perfil_com_spacy(texto) if usar_spacy else None
    if usar_spacy and perfil is None:
        st.caption("spaCy ou modelo pt_core_news_sm não disponível neste "
                   "ambiente: perfil calculado por expressões regulares, "
                   "método registrado no laudo.")
    perfil = perfil or perfil_texto(texto)

    resultado = auditar(
        texto=texto, detector=detector, versao_detector=versao,
        data_detector=data_detector.strftime("%d/%m/%Y"),
        escore_reportado=escore, genero=genero, idioma=idioma,
        condicao_declarada=condicao, base=base,
        nome_base=f"dados/{caminho_base.name}"
                  + (" (DEMONSTRAÇÃO, dados inventados)" if sintetica
                     else " (literatura, linhas rastreáveis)"),
        base_sintetica=sintetica, perfil=perfil)

    st.subheader("2. Laudo")
    fora_da_faixa = not (MIN_PALAVRAS_MVP <= perfil.n_palavras
                         <= MAX_PALAVRAS_MVP)
    if fora_da_faixa:
        st.warning(
            f"Fora do domínio do MVP: texto com {perfil.n_palavras} "
            f"palavras, fora da faixa de {MIN_PALAVRAS_MVP} a "
            "1.500 palavras. O nível é Indeterminado por "
            "esse motivo, mesmo que exista estrato na base.")
    nivel = resultado["nivel"]
    if nivel == "Indeterminado":
        st.error(f"Nível de cautela com o alerta: {nivel}. Sem base "
                 "suficiente para avaliar este alerta; ele não deve ser "
                 "usado como indício contra o estudante.")
    elif nivel == "Alto":
        st.warning(f"Nível de cautela com o alerta: {nivel}. O alerta é "
                   "pouco confiável neste perfil.")
    elif nivel == "Moderado":
        st.warning(f"Nível de cautela com o alerta: {nivel}. Exigir "
                   "evidência independente.")
    else:
        st.success(f"Nível de cautela com o alerta: {nivel}. Ainda assim, "
                   "alerta é indício, nunca prova.")
    for motivo in resultado["motivos_indeterminado"]:
        st.write(f"- Motivo: {motivo}.")

    if fora_da_faixa:
        st.caption("Gráficos omitidos: fora da faixa do MVP, nenhum número "
                   "do estrato é apresentado como se valesse para este "
                   "texto. A evidência encontrada continua descrita no "
                   "laudo abaixo, como contexto.")
    else:
        fig_fpr = grafico_fpr(resultado)
        if fig_fpr is not None:
            st.pyplot(fig_fpr)
            plt.close(fig_fpr)
        elif not resultado.get("estrato"):
            st.info(
                "Gráfico de falso alarme não aparece neste caso: a base "
                "em uso não tem estrato (grupo de textos comparáveis na "
                f"base) para {detector}, "
                f"{versao if versao.lower().startswith('versão') else 'versão ' + versao}, "
                f"{dict(GENEROS).get(genero, genero).lower()} na faixa de "
                f"{FAIXAS.get(perfil.faixa_palavras, perfil.faixa_palavras)}. "
                "Sem esse grupo, não há "
                "taxa de falso alarme para desenhar.")
        else:
            st.info(
                "Gráfico de falso alarme não aparece neste caso: o "
                "estrato (grupo de textos comparáveis na base) encontrado "
                "não tem textos humanos de referência em número que "
                "permita calcular a taxa e o intervalo do gráfico.")
        fig_vpp = grafico_vpp(resultado)
        if fig_vpp is not None:
            st.pyplot(fig_vpp)
            plt.close(fig_vpp)
        else:
            st.caption(
                "Gráfico de cenários de valor preditivo não aparece neste "
                "caso: falta taxa de detecção de textos de IA comparáveis "
                "na base para este detector e este perfil, então esse "
                "cálculo não tem base.")

    laudo_md = gerar_laudo_md(
        resultado, datetime.date.today().strftime("%d/%m/%Y"))
    st.subheader("Laudo completo")
    st.markdown(laudo_md)
    col_md, col_txt = st.columns(2)
    with col_md:
        st.download_button("Baixar laudo (.md)", laudo_md,
                           file_name="laudo_auditia.md",
                           mime="text/markdown")
    with col_txt:
        st.download_button("Baixar laudo (.txt)", laudo_md,
                           file_name="laudo_auditia.txt",
                           mime="text/plain")


if __name__ == "__main__":
    main()
