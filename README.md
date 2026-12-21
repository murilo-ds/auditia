# AuditIA: auditoria estatística de alertas de detectores de IA

Trabalho em grupo do Projeto Integrador III, Ciência de Dados, UEPB.
Eixo Educação e Inclusão Digital, ODS 4 e ODS 16.

Detectores de texto gerado por IA também marcam textos humanos, sobretudo
escrita formal e previsível. Quando o escore vira acusação, o estudante é
punido sem evidência verificável. O AuditIA não é outro detector: ele
audita o alerta de um detector existente. Dado texto, detector, versão,
data e escore reportado, procura na base de evidência quantos textos
humanos comparáveis foram marcados, calcula a taxa de falso alarme com
intervalo de confiança e entrega um laudo com nível de cautela, cenários
de valor preditivo e o que o resultado não prova. Sem evidência aplicável,
inclusive com versão divergente da registrada na base, o laudo responde
**Indeterminado** em vez de inventar um número.

## Como rodar

Python 3.10 ou mais novo, na pasta do projeto:

```bash
pip install -r requirements.txt
streamlit run app.py
```

O perfil do texto usa spaCy se o modelo estiver instalado
(`python -m spacy download pt_core_news_sm`). Sem ele, usa expressões
regulares e o método fica registrado no laudo. O scikit-learn é só
conferência opcional no módulo de validação.

Sem interface:

```bash
python3 -m unittest discover -s testes -v
python3 gerar_exemplos.py
python3 validacao.py dados/exemplo_medicoes_sinteticas.csv
python3 validacao.py dados/base_evidencia.csv
```

Na base de literatura, a validação mostra as linhas agregadas fora da
matriz de confusão: elas resumem k alarmes em n textos, sem verdade
individual conferível. A matriz só usa medições individuais.

## Exemplo

`texto_exemplo.txt` é um texto fictício de 328 palavras, dentro da faixa
do MVP.

- Base de literatura, GPTZero, versão não informada: laudo
  **Indeterminado**, com os motivos. A base não tem medição aplicável a
  resumo acadêmico em português com amostra suficiente, e o sistema não
  transporta número de outro idioma, época ou gênero.
- Base sintética, com detector e versão conferidos nos campos: nível
  **Alto**, 3 de 120 textos humanos marcados, IC 95% de 0,9% a 7,1%.
  Essa base é inventada, só mostra o formato do laudo. Não é resultado
  medido.

`exemplo_laudo_literatura.md` e `exemplo_laudo.md` são esses dois laudos
gerados pelo código; `python3 gerar_exemplos.py` gera os dois de novo.

## O que "risco" significa aqui

Não é a probabilidade de o texto ser humano nem de ser de IA. A origem de
um caso concreto é desconhecida e nenhum sistema a estima a partir do
escore. O AuditIA estima a **confiabilidade do alerta** em textos de
perfil comparável: taxa de falso alarme no estrato (k de n textos humanos
de referência marcados, com intervalo de Wilson), nível de cautela pelo
limite superior do intervalo e valor preditivo em cenários declarados de
prevalência.

O perfil do texto (extensão, diversidade lexical MTLD, variação do
comprimento das frases) só localiza o texto num estrato e avisa quando ele
está fora do domínio da base. Usar formalidade como prova de autoria
repetiria o erro que o projeto critica.

## Regra de cálculo

- **Positivo é o alarme do detector.** Falso positivo é alarme em texto
  humano. Nas linhas de Weber-Wulff et al. (2023), a convenção da fonte é
  "acusação falsa" (falso positivo mais falso positivo parcial), registrada
  em `rotulo_detector`.
- **Escopo**: pt-BR, resumo acadêmico ou texto acadêmico curto, 300 a
  1.500 palavras. A interface só oferece essas opções; outros idiomas e
  gêneros (en, redacao_enem) existem só nas linhas da literatura, como
  contexto. Detector e versão são listas tiradas da base, com campo livre
  para valor fora dela. Sem estrato, a tela diz por que o gráfico de falso
  alarme não aparece.
- **Estrato**: detector, versão, idioma, gênero, faixa de palavras (menos
  de 300; 300 a 799; 800 a 1.500; 1.501 a 2.999; 3.000 ou mais) e condição
  declarada (humano puro, traduzido ou polido).
- **Recuo**: sem estrato exato, o nível 1 agrega a faixa de palavras,
  mantendo detector, idioma, gênero e condição, e o laudo declara o recuo.
  O nível 2 agrega também o gênero, mas é só contexto e não gera nível de
  cautela. Nunca se recua cruzando idioma nem detector.
- **Indeterminado**, com o motivo no laudo, quando: n abaixo de 100 textos
  humanos de referência; versão ausente no caso ou nas medições;
  aplicabilidade baixa, no todo ou em parte; versão do caso divergente das
  medidas na base; medição antiga diante de mudança de versão; texto fora
  de 300 a 1.500 palavras; só recuo de nível 2; ou nenhum estrato para
  aquele detector e versão. Fora da faixa sai Indeterminado mesmo com a
  base sintética, e a interface avisa antes e ao emitir o laudo.

Fórmulas:

- FPR = FP / (FP + VN) = k / n no estrato de textos humanos.
- Wilson 95% (z = 1,96) para k/n. Zero eventos não é taxa zero: 0/18 tem
  limite superior de cerca de 17,6%.
- Nível pelo limite superior U: Baixo se U até 1%, Moderado se U até 5%,
  Alto acima de 5%, Indeterminado sem estrato aplicável ou com n abaixo de
  100. Os cortes são decisão institucional, não fato científico; o laudo
  mostra a sensibilidade a cortes alternativos (0,5%/3%, 1%/5%, 2%/10%).
- VPP(π) = TPR·π / (TPR·π + FPR·(1 − π)), prevalência π de 2%, 10% e 30%,
  com a TPR de textos de IA pura comparáveis. Sem essa TPR, o valor
  preditivo não é calculado. A chance de um alerta recair sobre um humano,
  no cenário, é 1 − VPP.
- F(x), quando a base guarda escores brutos individuais: proporção dos
  textos humanos de referência com escore maior ou igual ao do caso. É
  frequência de escores tão altos entre humanos comparáveis, não
  probabilidade de o texto do caso ser humano.

Exemplo: 3 de 120 marcados dão FPR de 2,5%, IC 95% de 0,9% a 7,1%. O
limite superior passa de 5%, nível Alto. É a incerteza que manda.

## Bases de dados

`dados/base_evidencia.csv` é a base real. Só entram linhas da literatura
com k/n rastreáveis, cada uma com DOI, nível de evidência, aplicabilidade
e observação do recorte:

- Weber-Wulff et al. (2023), DOI 10.1007/s40979-023-00146-z: GPTZero com
  3/9 acusações falsas em documentos humanos em inglês e 6/9 em humanos
  traduzidos por máquina (os 9/18 citados com frequência, versões de mar a
  mai/2023); Turnitin com 0/18, registrado como 0/9 em cada subgrupo,
  porque o zero total implica zero nos dois.
- Ribeiro e Righetto (2026), DOI 10.22167/2675-6528-202602261: GPTZero com
  0 falsos positivos em 100 redações humanas tipo Enem selecionadas por
  nota alta. Aplicabilidade baixa: seleção viesada, versão e data da
  medição não informadas.

Fora da base, e por quê:

- Liang et al. (2023): a média de 61,3% mistura 7 detectores sobre as
  mesmas 91 redações TOEFL em inglês. Não vira k/n de um detector sem
  inventar. O recorte correto para citar é "7 detectores, 91 textos,
  inglês, 2023".
- Martins (2025): ZeroGPT em 100 parágrafos de um único livro, FP entre
  26% e 40% conforme rodada e agrupamento. Faixa com dependência entre
  observações não é um k/n único.
- Números de fornecedor, como FPR abaixo de 0,03% autorrelatado pelo
  GPTZero: nível N4, conflito de interesse, benchmarks em inglês.
- Médias entre ferramentas e percentuais sem n explícito.

Todas as linhas atuais têm aplicabilidade baixa para o perfil do MVP.
GPTZero e ZeroGPT são os detectores da validação piloto planejada, ainda
sem medições próprias; o ZeroGPT não foi validado por este projeto e
nenhuma linha dele entra como estimativa.

Para texto acadêmico em português, a base atual responde Indeterminado.
Não é defeito do protótipo, é a lacuna que o projeto aponta. Sair do
Indeterminado exige medir: corpus próprio com verdade-terreno, cerca de
100 textos humanos e 100 de IA por estrato prioritário, nos 2 detectores
do piloto, em 3 datas, com consentimento e sem reter textos
identificáveis.

`dados/exemplo_medicoes_sinteticas.csv` é a base de demonstração, separada
da real e rotulada como sintética no detector, na fonte, na observação de
cada linha e no laudo. São 340 medições inventadas com semente fixa
(`dados/gerar_base_sintetica.py` regenera o arquivo): 3 alarmes em 120
textos humanos, 108 em 120 de IA pura e 55 em 100 de IA editada, resumo
acadêmico em pt-BR de 300 a 799 palavras. Serve para demonstrar o fluxo e
testar o código. Nunca misturar com a base de evidência. O `hash_texto`
das linhas sintéticas é fictício, derivado do identificador da linha.

### Esquema e medições próprias

Colunas: `id_medicao, data_medicao, detector, versao_detector, idioma,
genero, n_palavras, faixa_palavras, condicao, gerador_ia, grupo_declarado,
escore_bruto, rotulo_detector, alarme, fonte, referencia_doi,
nivel_evidencia, aplicabilidade, hash_texto, n_textos, k_alarmes,
observacao`.

Medição própria é um texto por linha (`n_textos` 1, `k_alarmes` igual a
`alarme`); linha agregada resume k alarmes em n textos. `condicao` aceita
humano_puro, humano_traduzido, humano_polido, ia_pura, ia_editada,
ia_parafraseada e misto. `grupo_declarado` (L1, L2 ou NA) só recebe
metadado declarado com consentimento; nunca inferir língua materna,
deficiência ou outro atributo a partir do texto.

Para adicionar medições: corpus com proveniência documentada (humanos
consentidos ou públicos anteriores a nov/2022; IA com gerador, versão,
data e prompt registrados); consulta a cada detector registrando versão,
data, escore bruto e rótulo, repetida em pelo menos 3 datas; uma linha por
texto, `fonte` igual a propria, `hash_texto` com o SHA-256 e sem guardar o
texto; conferência com `python3 validacao.py seu_arquivo.csv` antes de
juntar as linhas à base, mantendo a aplicabilidade honesta.

## Arquivos

- `auditia_core.py`: lógica pura, só biblioteca padrão. Perfil, MTLD,
  Wilson, FPR, VPP, nível de cautela, estrato com recuo, hash e laudo em
  Markdown.
- `app.py`: interface Streamlit em página única. Seleção da base, entrada
  do caso (texto colado ou .txt e metadados, com aviso de fora de
  domínio), laudo com gráficos de FPR e de VPP por prevalência, download
  em .md e .txt. Ao trocar a base, detector e versão acompanham a base,
  sem apagar edição manual.
- `validacao.py`: matriz de confusão e taxas com Wilson por estrato, a
  partir de medições próprias. O agrupamento padrão inclui a condição,
  para a TPR de IA pura não se misturar com a de IA editada; agrupar sem
  condição emite aviso. `alarme` fora de 0/1 em medição individual é
  rejeitado com erro.
- `gerar_exemplos.py`: gera os dois laudos de exemplo rodando o núcleo.
- `protocolo_compreensao.md`: protocolo de validação de compreensão do
  laudo com 5 a 10 avaliadores, 10 perguntas com gabarito e meta de 80%.
  Etapa pendente.
- `testes/test_auditia.py`: 27 testes com unittest. Wilson, VPP, nível,
  fronteiras da faixa do MVP, versão exata contra não informada,
  aplicabilidade baixa, F(x), validação estrita da base e da matriz.
- `texto_exemplo.txt`: texto fictício da demonstração, sem cabeçalho.
  Interface, testes e `gerar_exemplos.py` usam o mesmo arquivo.

Pilha: núcleo em Python com biblioteca padrão, pandas na interface e na
validação, spaCy opcional no perfil, matplotlib nos gráficos,
scikit-learn como conferência opcional, base em CSV versionado. SQLite é
evolução planejada para o histórico agregado de laudos, não está no MVP.

## Privacidade

Texto de estudante é dado pessoal. No MVP, o texto é processado em memória
na sessão, não é gravado em disco nem enviado a serviço externo; o laudo
guarda só hash SHA-256, perfil agregado e metadados. Para uso real: rodar
na infraestrutura da instituição, finalidade definida, acesso restrito,
prazo de retenção e consulta ao encarregado de dados e à procuradoria. O
art. 20 da LGPD garante revisão de decisão tomada unicamente com base em
tratamento automatizado; o laudo torna o critério explícito e contestável,
não automatiza a punição. Isto não é parecer jurídico.

## Limites

- A base de literatura é pequena e antiga para os detectores atuais. A
  evidência expira quando o produto muda de versão, e o sistema responde
  Indeterminado em vez de fingir atualidade.
- Não há medição aplicável a texto acadêmico em português na base atual. O
  nível calculado só aparece na demonstração sintética.
- Os cortes de 1% e 5% são política institucional proposta, sem validação
  com avaliadores.
- A TPR dos cenários vem de IA pura. Em IA editada ou parafraseada a
  detecção cai, e o VPP real pode ser menor que o do cenário.
- O laudo pode ser lido como selo, "Baixo" como culpa e "Alto" como
  inocência. O texto de limites e o encaminhamento não punitivo existem
  contra essa leitura, mas ela precisa ser testada com professores.
- Validação pendente: cobertura dos intervalos, estabilidade entre datas,
  equidade entre grupos declarados, compreensão do laudo e efeito sobre a
  decisão. O protocolo de compreensão está pronto; o teste com avaliadores
  não foi feito.

## Referências das linhas da base

WEBER-WULFF, D. et al. Testing of detection tools for AI-generated text.
International Journal for Educational Integrity, v. 19, n. 1, art. 26,
2023. Disponível em: <https://doi.org/10.1007/s40979-023-00146-z>. Acesso
em: 20 dez. 2026.

RIBEIRO, L. L.; RIGHETTO, A. J. Entre o artificial e o humano:
identificação de textos humanizados no Enem por features linguísticas.
Revista Estratégias e Soluções, v. 7, 2026. Disponível em:
<https://doi.org/10.22167/2675-6528-202602261>. Acesso em: 20 dez. 2026.

LIANG, W. et al. GPT detectors are biased against non-native English
writers. Patterns, v. 4, n. 7, art. 100779, 2023. Disponível em:
<https://doi.org/10.1016/j.patter.2023.100779>. Acesso em: 20 dez. 2026.
Fora da base, pelo motivo explicado acima.
