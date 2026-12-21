# Laudo de auditoria AuditIA

- Data do laudo: 14/12/2026
- Caso (código de identificação do texto, hash SHA-256, sem guardar o texto): `ef7f4d0b067c2f39170d3592be0cf2fc62e0a6bfcf57e19d9a78128b4b22fa71`
- Base de evidência: dados/base_evidencia.csv (literatura, linhas rastreáveis)
- Versão da base: v1 de 14/12/2026
- Versão do código: v1

## 1. Resultado reportado pelo detector, como recebido

- Detector: GPTZero
- Versão informada: não informada
- Data da consulta ao detector: 14/12/2026
- Escore ou rótulo reportado: 82% IA (valor fictício, só para montar o exemplo)

O escore acima é o que o detector entregou. Ele não é probabilidade de autoria e este laudo não o converte em probabilidade de autoria.

## 2. Perfil do texto

- Gênero declarado: resumo acadêmico; idioma: português do Brasil; condição declarada: humano, sem assistência de IA declarada
- Extensão: 328 palavras em 10 frases (faixa de 300 a 799 palavras)
- Comprimento médio da frase: 32,8 palavras (desvio-padrão 9,7)
- Diversidade lexical (MTLD): 127,2
- Método do perfil: expressões regulares (biblioteca padrão do Python)

O perfil serve apenas para localizar o texto num estrato da base (grupo de textos comparáveis) e avisar quando ele está fora do domínio dela. Perfil não é veredito: texto formal e previsível também é escrito por pessoas.

## 3. Evidência em textos comparáveis

- Estrato usado: apenas detector, idioma e condição iguais; gênero e faixa agregados (contexto)
- Textos humanos de referência marcados pelo detector: 0 de 100 (0,0%; margem de incerteza de 95%: 0,0% a 3,7%)
- Aplicabilidade a este perfil: baixa
- Versões do detector nas medições: não informada
- Observação da base: Ribeiro e Righetto (2026): GPTZero com 0 falsos positivos em 100 redações humanas tipo Enem selecionadas por nota alta (acima de 700). Seleção viesada, versão e data da medição não informadas; não estima a taxa em textos acadêmicos em português.
- Referência: https://doi.org/10.22167/2675-6528-202602261

## 4. Nível de cautela com o alerta

**Indeterminado**

Sem base suficiente para avaliar este alerta. Ele não deve ser usado como indício contra o estudante.
- Motivo: só há evidência agregada de outros gêneros ou faixas de extensão; isso é contexto, não estimativa para este perfil.
- Motivo: a versão do detector nas medições da base não foi informada.
- Motivo: a versão do detector no caso não foi informada.
- Motivo: aplicabilidade da evidência a este perfil é baixa (outra época, outro recorte de textos ou seleção viesada).

O nível sai do limite superior do intervalo de confiança da taxa de falso alarme no estrato (Baixo até 1%, Moderado até 5%, Alto acima de 5%, sempre com pelo menos 100 textos de referência). Esses cortes são decisão institucional, não fato científico. Sensibilidade:

| Limite Baixo | Limite Moderado | Nível resultante |
| --- | --- | --- |
| 0,5% | 3,0% | Indeterminado |
| 1,0% | 5,0% | Indeterminado |
| 2,0% | 10,0% | Indeterminado |

## 5. Cenários de valor preditivo

Não calculado: sem taxa de detecção de textos de IA comparáveis na base para este detector e este perfil, não há como estimar quantos alertas seriam verdadeiros. Inventar esse número produziria um resultado sem lastro.

## 6. O que este laudo não diz

- Não afirma que o texto é humano e não afirma que o texto é de IA.
- Não prova autoria, não prova fraude e não substitui o processo de avaliação nem o contraditório.
- Não vale para outro detector, outra versão, outro idioma ou outro gênero de texto.
- Nível Baixo não é culpa e nível Alto não é inocência: o nível fala da confiabilidade do alerta, não do estudante.

## 7. Encaminhamento sugerido, não punitivo

1. Conversar com o estudante sobre o processo de escrita, sem tratar o alerta como acusação.
2. Pedir rascunhos, histórico de versões e fontes consultadas.
3. Verificação oral focada em compreensão do conteúdo, não em memorização.
4. Procurar evidência independente e verificável, por exemplo referências inexistentes ou coincidências conferíveis.
5. Se a única evidência for o escore do detector, não aplicar sanção com base nele.

## 8. Privacidade e rastreabilidade

O texto foi processado em memória e não foi guardado por este sistema. O laudo guarda apenas o código de identificação do texto (hash SHA-256), o perfil agregado e os metadados do caso. Texto de estudante é dado pessoal: tratar conforme a LGPD, com finalidade definida e acesso restrito.
