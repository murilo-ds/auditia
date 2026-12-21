"""Gera os dois laudos de exemplo: sintético com nível, literatura
Indeterminado. Uso: python3 gerar_exemplos.py"""

from pathlib import Path

from auditia_core import auditar, carregar_base, gerar_laudo_md

RAIZ = Path(__file__).resolve().parent
DATA_LAUDO = "14/12/2026"

# Mesmo texto_exemplo.txt da interface e dos testes, sem cabeçalho,
# para o hash ser o do texto demonstrado.
TEXTO_EXEMPLO = (RAIZ / "texto_exemplo.txt").read_text(encoding="utf-8").strip()


def main() -> None:
    base_sintetica = carregar_base(RAIZ / "dados" / "exemplo_medicoes_sinteticas.csv")
    resultado_sintetico = auditar(
        texto=TEXTO_EXEMPLO,
        detector="Detector Exemplo (sintético)",
        versao_detector="demo-1.0",
        data_detector="14/12/2026",
        escore_reportado="82% IA (valor fictício da demonstração)",
        genero="resumo_academico",
        idioma="pt-BR",
        base=base_sintetica,
        nome_base="dados/exemplo_medicoes_sinteticas.csv (DEMONSTRAÇÃO, dados inventados)",
        base_sintetica=True,
    )
    (RAIZ / "exemplo_laudo.md").write_text(
        gerar_laudo_md(resultado_sintetico, DATA_LAUDO), encoding="utf-8")
    print(f"exemplo_laudo.md: nível {resultado_sintetico['nivel']}, "
          f"perfil com {resultado_sintetico['perfil']['n_palavras']} palavras")

    base_literatura = carregar_base(RAIZ / "dados" / "base_evidencia.csv")
    resultado_literatura = auditar(
        texto=TEXTO_EXEMPLO,
        detector="GPTZero",
        versao_detector="não informada",
        data_detector="14/12/2026",
        escore_reportado="82% IA (valor fictício, só para montar o exemplo)",
        genero="resumo_academico",
        idioma="pt-BR",
        base=base_literatura,
        nome_base="dados/base_evidencia.csv (literatura, linhas rastreáveis)",
        base_sintetica=False,
    )
    (RAIZ / "exemplo_laudo_literatura.md").write_text(
        gerar_laudo_md(resultado_literatura, DATA_LAUDO), encoding="utf-8")
    print(f"exemplo_laudo_literatura.md: nível {resultado_literatura['nivel']}")


if __name__ == "__main__":
    main()
