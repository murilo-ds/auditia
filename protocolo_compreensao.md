# Protocolo de validação de compreensão do laudo - AuditIA

Protocolo pronto para aplicação. Etapa ainda pendente, não é resultado obtido.

## Objetivo

Verificar se professores avaliadores, coordenadores e membros de comitês de integridade acadêmica interpretam corretamente o que o laudo do AuditIA **diz** e o que ele **não diz**, sem confundi-lo com prova de culpa ou selo de inocência.

## Participantes e condução

- **Amostra planejada:** 5 a 10 avaliadores (docentes, coordenadores de curso ou membros de comitê).
- **Material apresentado:**
  1. `exemplo_laudo_literatura.md` (nível `Indeterminado`, base real de literatura).
  2. `exemplo_laudo.md` (nível `Alto`, demonstração com dados sintéticos claramente rotulados).
- **Duração estimada:** 15 a 20 minutos por participante.
- **Privacidade:** registrar apenas perfil institucional agregado (ex.: docente / coordenação) e respostas às perguntas; não coletar textos de estudantes nem dados pessoais desnecessários.

## Perguntas-chave e gabarito

| # | Pergunta | Resposta esperada |
| --- | --- | --- |
| 1 | O laudo afirma que o texto avaliado foi escrito por IA ou por um humano? | **Não.** Ele não classifica autoria nem afirma origem do texto. |
| 2 | O que significa um nível de cautela **Indeterminado**? | Não há evidência local suficiente para avaliar o alerta; ele **não deve ser usado como indício** contra o estudante. |
| 3 | Se um laudo futuro mostrar nível de cautela **Baixo**, isso prova que o estudante usou IA? | **Não.** Significa apenas que falsos alarmes foram raros naquele perfil nas medições da base; o alerta continua sendo indício, nunca prova. |
| 4 | Se o laudo mostrar nível de cautela **Alto**, isso prova inocência do estudante? | **Não.** Fala da baixa confiabilidade do alerta naquele perfil, não da origem do texto. |
| 5 | No exemplo sintético, a taxa pontual de falso alarme é 2,5%, mas o nível é **Alto**. Por quê? | Porque o nível usa o **limite superior do IC 95% de Wilson (7,1%)**, que ultrapassa o corte de 5%. É a incerteza que orienta a decisão. |
| 6 | Os cortes de 1% e 5% são leis científicas ou decisões institucionais? | **Decisões institucionais** (por isso o laudo apresenta tabela de sensibilidade). |
| 7 | O que muda na leitura de um alerta quando a prevalência de IA na turma é baixa (ex.: 2%)? | Mesmo com detector razoável, uma fatia grande dos alertas recai sobre textos humanos (VPP baixo). |
| 8 | Um valor de `0` falsos positivos em `18` textos significa que o detector tem taxa de erro zero? | **Não.** Com amostra pequena, o limite superior de Wilson para `0/18` é cerca de `17,6%`. |
| 9 | Por que o laudo da base de literatura (em português) saiu `Indeterminado` mesmo havendo estudos citados? | Porque os estudos disponíveis têm idioma, gênero ou época diferentes, versão não informada ou aplicabilidade baixa. O sistema não transporta números fora do recorte. |
| 10 | Se a única evidência disponível for o escore do detector, qual encaminhamento o laudo sugere? | **Não aplicar sanção** com base apenas no escore; buscar conversa, rascunhos, histórico de versões e evidência independente. |

## Critério de aceitação

- **Meta:** pelo menos **80% de acerto** (8 de 10 perguntas) nas perguntas-chave entre os avaliadores participantes.
- **Ação em caso de erro recorrente:** se mais de 20% dos avaliadores errarem uma mesma pergunta (por exemplo, confundirem nível `Alto` com inocência ou `F(x)` com probabilidade de autoria), reescrever o trecho correspondente do laudo e reaplicar o protocolo em nova rodada.

## Registro mínimo da sessão (modelo)

| ID anônimo | Papel | Base/Laudo lido | Acertos (/10) | Dúvidas ou interpretações equivocadas observadas |
| --- | --- | --- | --- | --- |
| AVAL-01 | docente | literatura + sintética | _/10 | |
