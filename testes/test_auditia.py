"""Testes do AuditIA. Da raiz: python3 -m unittest discover -s testes"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from auditia_core import (  # noqa: E402
    VERSAO_BASE, VERSAO_CODIGO, auditar, carregar_base, faixa_de_palavras,
    gerar_laudo_md, hash_texto, mtld, nivel_cautela, perfil_texto,
    tokenizar, vpp, wilson,
)

RAIZ = Path(__file__).resolve().parents[1]


class TestWilson(unittest.TestCase):
    def test_9_de_18(self):
        # Weber-Wulff et al. (2023), GPTZero: IC 95% de cerca de 29% a 71%.
        inferior, superior = wilson(9, 18)
        self.assertAlmostEqual(inferior, 0.29, delta=0.01)
        self.assertAlmostEqual(superior, 0.71, delta=0.01)

    def test_0_de_18(self):
        # Turnitin no mesmo estudo: zero observado não é taxa zero.
        inferior, superior = wilson(0, 18)
        self.assertEqual(inferior, 0.0)
        self.assertAlmostEqual(superior, 0.176, delta=0.005)

    def test_3_de_120(self):
        inferior, superior = wilson(3, 120)
        self.assertAlmostEqual(inferior, 0.009, delta=0.003)
        self.assertAlmostEqual(superior, 0.071, delta=0.003)

    def test_entrada_invalida(self):
        with self.assertRaises(ValueError):
            wilson(5, 4)
        with self.assertRaises(ValueError):
            wilson(0, 0)


class TestVPP(unittest.TestCase):
    def test_tabela_da_fundamentacao(self):
        # Seção 2.2 da fundamentação: TPR de 90%.
        esperado = {
            (0.05, 0.01): 0.826, (0.05, 0.05): 0.486, (0.05, 0.10): 0.321,
            (0.20, 0.01): 0.957, (0.20, 0.05): 0.818, (0.20, 0.10): 0.692,
        }
        for (pi, fpr), valor in esperado.items():
            with self.subTest(pi=pi, fpr=fpr):
                self.assertAlmostEqual(vpp(0.90, fpr, pi), valor, delta=0.002)


class TestNivelCautela(unittest.TestCase):
    def test_limites(self):
        self.assertEqual(nivel_cautela(0.01, 500), "Baixo")
        self.assertEqual(nivel_cautela(0.0101, 500), "Moderado")
        self.assertEqual(nivel_cautela(0.05, 500), "Moderado")
        self.assertEqual(nivel_cautela(0.0501, 500), "Alto")

    def test_n_abaixo_do_minimo_e_indeterminado(self):
        self.assertEqual(nivel_cautela(0.001, 99), "Indeterminado")
        self.assertEqual(nivel_cautela(0.001, 100), "Baixo")

    def test_sem_estrato_aplicavel(self):
        self.assertEqual(nivel_cautela(0.001, 500, aplicavel=False),
                         "Indeterminado")
        self.assertEqual(nivel_cautela(None, 500), "Indeterminado")


class TestPerfilEHash(unittest.TestCase):
    def test_perfil_basico(self):
        perfil = perfil_texto("Um dois três. Quatro cinco seis sete!")
        self.assertEqual(perfil.n_palavras, 7)
        self.assertEqual(perfil.n_frases, 2)
        self.assertEqual(perfil.faixa_palavras, "menos_de_300")

    def test_faixas(self):
        self.assertEqual(faixa_de_palavras(299), "menos_de_300")
        self.assertEqual(faixa_de_palavras(300), "300_a_799")
        self.assertEqual(faixa_de_palavras(800), "800_a_1500")
        self.assertEqual(faixa_de_palavras(1500), "800_a_1500")
        self.assertEqual(faixa_de_palavras(1501), "1501_a_2999")
        self.assertEqual(faixa_de_palavras(3000), "3000_ou_mais")

    def test_mtld_texto_curto(self):
        self.assertIsNone(mtld(tokenizar("poucas palavras aqui")))

    def test_hash_estavel_e_sensivel_ao_conteudo(self):
        self.assertEqual(hash_texto("texto  de   exemplo"),
                         hash_texto("texto de exemplo"))
        self.assertNotEqual(hash_texto("texto de exemplo"),
                            hash_texto("outro texto de exemplo"))
        self.assertEqual(len(hash_texto("x")), 64)


class TestAuditoriaComBasesReais(unittest.TestCase):
    def _auditar(self, base, nome, detector, versao, sintetica):
        texto = (RAIZ / "texto_exemplo.txt").read_text(encoding="utf-8")
        return auditar(
            texto=texto, detector=detector, versao_detector=versao,
            data_detector="14/12/2026", escore_reportado="82% IA",
            genero="resumo_academico", idioma="pt-BR", base=base,
            nome_base=nome, base_sintetica=sintetica)

    def test_base_sintetica_gera_nivel_calculado(self):
        base = carregar_base(RAIZ / "dados" / "exemplo_medicoes_sinteticas.csv")
        r = self._auditar(base, "sintetica", "Detector Exemplo (sintético)",
                          "demo-1.0", True)
        self.assertEqual(r["estrato"]["n"], 120)
        self.assertEqual(r["estrato"]["k"], 3)
        self.assertEqual(r["nivel"], "Alto")  # limite superior de 7,1%
        self.assertEqual(len(r["cenarios_vpp"]), 3)
        self.assertAlmostEqual(r["tpr"], 0.90)

    def test_base_literatura_portugues_e_indeterminado(self):
        base = carregar_base(RAIZ / "dados" / "base_evidencia.csv")
        r = self._auditar(base, "literatura", "GPTZero", "não informada", False)
        self.assertEqual(r["nivel"], "Indeterminado")
        self.assertTrue(r["motivos_indeterminado"])
        self.assertEqual(r["cenarios_vpp"], [])

    def test_detector_sem_nenhuma_medicao(self):
        base = carregar_base(RAIZ / "dados" / "base_evidencia.csv")
        r = self._auditar(base, "literatura", "Detector Inexistente",
                          "1.0", False)
        self.assertEqual(r["nivel"], "Indeterminado")
        self.assertIsNone(r["estrato"])

    def _auditar_sintetica_com_n_palavras(self, n_palavras):
        base = carregar_base(RAIZ / "dados" / "exemplo_medicoes_sinteticas.csv")
        texto = " ".join(["palavra"] * n_palavras) + "."
        return auditar(
            texto=texto, detector="Detector Exemplo (sintético)",
            versao_detector="demo-1.0", data_detector="14/12/2026",
            escore_reportado="82% IA", genero="resumo_academico",
            idioma="pt-BR", base=base, nome_base="sintetica",
            base_sintetica=True)

    def test_fronteiras_da_faixa_do_mvp(self):
        # Fora de 300 a 1.500 palavras: Indeterminado, mesmo com estrato.
        for n_palavras, nivel_esperado in [(299, "Indeterminado"),
                                           (300, "Alto"),
                                           (1500, "Alto"),
                                           (1501, "Indeterminado")]:
            with self.subTest(n_palavras=n_palavras):
                r = self._auditar_sintetica_com_n_palavras(n_palavras)
                self.assertEqual(r["perfil"]["n_palavras"], n_palavras)
                self.assertEqual(r["nivel"], nivel_esperado)
                if nivel_esperado == "Indeterminado":
                    self.assertTrue(any("fora da faixa do MVP" in m
                                        for m in r["motivos_indeterminado"]))
                    self.assertEqual(r["cenarios_vpp"], [])
                    self.assertIsNone(r["f_condicional"])
                else:
                    self.assertEqual(r["motivos_indeterminado"], [])

    def test_laudo_traz_hash_completo_e_versoes(self):
        base = carregar_base(RAIZ / "dados" / "exemplo_medicoes_sinteticas.csv")
        r = self._auditar(base, "dados/exemplo_medicoes_sinteticas.csv",
                          "Detector Exemplo (sintético)", "demo-1.0", True)
        laudo = gerar_laudo_md(r, "14/12/2026")
        texto = (RAIZ / "texto_exemplo.txt").read_text(encoding="utf-8")
        self.assertIn(hash_texto(texto), laudo)
        self.assertIn("dados/exemplo_medicoes_sinteticas.csv", laudo)
        self.assertIn(VERSAO_BASE, laudo)
        self.assertIn(VERSAO_CODIGO, laudo)

    def test_texto_exemplo_e_a_fonte_dos_exemplos(self):
        # Fonte única: mesmo texto, hash e perfil; arquivo sem cabeçalho.
        import gerar_exemplos
        texto = (RAIZ / "texto_exemplo.txt").read_text(encoding="utf-8")
        self.assertEqual(texto.strip(), gerar_exemplos.TEXTO_EXEMPLO)
        self.assertEqual(hash_texto(texto),
                         hash_texto(gerar_exemplos.TEXTO_EXEMPLO))
        self.assertEqual(perfil_texto(texto).n_palavras,
                         perfil_texto(gerar_exemplos.TEXTO_EXEMPLO).n_palavras)
        self.assertFalse(texto.lstrip().upper().startswith("TEXTO FICT"))

    def test_base_literatura_nao_tem_linha_sintetica(self):
        base = carregar_base(RAIZ / "dados" / "base_evidencia.csv")
        self.assertTrue(all(l["fonte"] == "literatura" for l in base))
        self.assertTrue(all(l["referencia_doi"] for l in base))

    def test_versao_exata_nao_se_mistura_com_nao_informada(self):
        base = [
            {
                "detector": "DetX", "versao_detector": "v2.0", "idioma": "pt-BR",
                "genero": "resumo_academico", "faixa_palavras": "300_a_799",
                "condicao": "humano_puro", "aplicabilidade": "alta",
                "referencia_doi": "", "observacao": "", "_n": 120, "_k": 0,
            },
            {
                "detector": "DetX", "versao_detector": "nao_informada", "idioma": "pt-BR",
                "genero": "resumo_academico", "faixa_palavras": "300_a_799",
                "condicao": "humano_puro", "aplicabilidade": "baixa",
                "referencia_doi": "", "observacao": "", "_n": 100, "_k": 10,
            },
        ]
        texto = " ".join(["palavra"] * 350) + "."
        r = auditar(
            texto=texto, detector="DetX", versao_detector="v2.0",
            data_detector="14/12/2026", escore_reportado="80% IA",
            genero="resumo_academico", idioma="pt-BR", base=base,
            nome_base="teste", base_sintetica=False,
        )
        self.assertEqual(r["estrato"]["n"], 120)
        self.assertEqual(r["estrato"]["k"], 0)
        self.assertEqual(r["nivel"], "Moderado")

    def test_versao_divergente_explica_outra_versao(self):
        base = carregar_base(RAIZ / "dados" / "exemplo_medicoes_sinteticas.csv")
        texto = (RAIZ / "texto_exemplo.txt").read_text(encoding="utf-8")
        r = auditar(
            texto=texto, detector="Detector Exemplo (sintético)",
            versao_detector="demo-2.0", data_detector="14/12/2026",
            escore_reportado="82% IA", genero="resumo_academico",
            idioma="pt-BR", base=base, nome_base="sintetica",
            base_sintetica=True,
        )
        self.assertEqual(r["nivel"], "Indeterminado")
        self.assertIsNone(r["estrato"])
        self.assertTrue(any("outra versão" in m for m in r["motivos_indeterminado"]))

    def test_aplicabilidade_baixa_mista_bloqueia_nivel(self):
        base = [
            {
                "detector": "DetX", "versao_detector": "v1.0", "idioma": "pt-BR",
                "genero": "resumo_academico", "faixa_palavras": "300_a_799",
                "condicao": "humano_puro", "aplicabilidade": "alta",
                "referencia_doi": "", "observacao": "", "_n": 100, "_k": 0,
            },
            {
                "detector": "DetX", "versao_detector": "v1.0", "idioma": "pt-BR",
                "genero": "resumo_academico", "faixa_palavras": "300_a_799",
                "condicao": "humano_puro", "aplicabilidade": "baixa",
                "referencia_doi": "", "observacao": "", "_n": 50, "_k": 0,
            },
        ]
        texto = " ".join(["palavra"] * 350) + "."
        r = auditar(
            texto=texto, detector="DetX", versao_detector="v1.0",
            data_detector="14/12/2026", escore_reportado="80% IA",
            genero="resumo_academico", idioma="pt-BR", base=base,
            nome_base="teste", base_sintetica=False,
        )
        self.assertEqual(r["nivel"], "Indeterminado")
        self.assertTrue(any("aplicabilidade" in m for m in r["motivos_indeterminado"]))

    def test_f_condicional_ignora_versao_e_escala_incompativel(self):
        base = carregar_base(RAIZ / "dados" / "exemplo_medicoes_sinteticas.csv")
        texto = (RAIZ / "texto_exemplo.txt").read_text(encoding="utf-8")
        r_pct = auditar(
            texto=texto, detector="Detector Exemplo (sintético)",
            versao_detector="demo-1.0", data_detector="14/12/2026",
            escore_reportado="versão 2 - 82% IA", genero="resumo_academico",
            idioma="pt-BR", base=base, nome_base="sintetica",
            base_sintetica=True,
        )
        self.assertIsNotNone(r_pct["f_condicional"])
        self.assertAlmostEqual(r_pct["f_condicional"]["escore_observado"], 82.0)
        r_escala = auditar(
            texto=texto, detector="Detector Exemplo (sintético)",
            versao_detector="demo-1.0", data_detector="14/12/2026",
            escore_reportado="0.82", genero="resumo_academico",
            idioma="pt-BR", base=base, nome_base="sintetica",
            base_sintetica=True,
        )
        self.assertIsNone(r_escala["f_condicional"])

    def test_carregar_base_rejeita_k_maior_que_n(self):
        import tempfile
        with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, encoding="utf-8") as tmp:
            tmp.write("detector,idioma,condicao,n_textos,k_alarmes\n")
            tmp.write("DetX,pt-BR,humano_puro,10,12\n")
            caminho = Path(tmp.name)
        try:
            with self.assertRaises(ValueError):
                carregar_base(caminho)
        finally:
            caminho.unlink(missing_ok=True)


class TestValidacao(unittest.TestCase):
    def test_agrupamento_padrao_separa_condicao(self):
        from validacao import validar
        resultados = validar(RAIZ / "dados" / "exemplo_medicoes_sinteticas.csv")
        self.assertEqual(len(resultados), 3)
        por_condicao = {r["estrato"]["condicao"]: r for r in resultados}
        self.assertEqual(set(por_condicao),
                         {"humano_puro", "ia_pura", "ia_editada"})
        humano = por_condicao["humano_puro"]
        self.assertEqual((humano["fp"], humano["vn"]), (3, 117))
        self.assertAlmostEqual(humano["fpr"]["taxa"], 0.025)
        ia_pura = por_condicao["ia_pura"]
        self.assertEqual((ia_pura["vp"], ia_pura["fn"]), (108, 12))
        self.assertAlmostEqual(ia_pura["tpr"]["taxa"], 0.90)
        ia_editada = por_condicao["ia_editada"]
        self.assertEqual((ia_editada["vp"], ia_editada["fn"]), (55, 45))
        self.assertAlmostEqual(ia_editada["tpr"]["taxa"], 0.55)

    def test_agrupar_sem_condicao_avisa(self):
        import contextlib
        import io
        from validacao import validar
        saida = io.StringIO()
        with contextlib.redirect_stdout(saida):
            resultados = validar(
                RAIZ / "dados" / "exemplo_medicoes_sinteticas.csv",
                agrupar=["detector", "idioma", "genero"])
        self.assertIn("AVISO", saida.getvalue())
        self.assertIn("condicao", saida.getvalue())
        self.assertEqual(len(resultados), 1)
        self.assertEqual((resultados[0]["vp"], resultados[0]["fn"]),
                         (163, 57))

    def test_rejeita_alarme_invalido_em_linha_individual(self):
        import tempfile
        from validacao import validar
        with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, encoding="utf-8") as tmp:
            tmp.write("detector,idioma,genero,faixa_palavras,condicao,alarme,n_textos\n")
            tmp.write("DetX,pt-BR,resumo_academico,300_a_799,humano_puro,talvez,1\n")
            caminho = Path(tmp.name)
        try:
            with self.assertRaises(ValueError):
                validar(caminho)
        finally:
            caminho.unlink(missing_ok=True)


if __name__ == "__main__":
    unittest.main()
