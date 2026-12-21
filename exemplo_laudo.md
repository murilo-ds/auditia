# Laudo de auditoria AuditIA - DEMONSTRAÇÃO COM DADOS SINTÉTICOS

> **Atenção:** este laudo foi gerado com a base de demonstração, formada por medições inventadas para testar o fluxo. Nenhum número aqui descreve um detector real e nada aqui pode fundamentar decisão sobre um estudante.

- Data do laudo: 14/12/2026
- Caso (código de identificação do texto, hash SHA-256, sem guardar o texto): `ef7f4d0b067c2f39170d3592be0cf2fc62e0a6bfcf57e19d9a78128b4b22fa71`
- Base de evidência: dados/exemplo_medicoes_sinteticas.csv (DEMONSTRAÇÃO, dados inventados)
- Versão da base: v1 de 14/12/2026
- Versão do código: v1

## 1. Resultado reportado pelo detector, como recebido

- Detector: Detector Exemplo (sintético)
- Versão informada: demo-1.0
- Data da consulta ao detector: 14/12/2026
- Escore ou rótulo reportado: 82% IA (valor fictício da demonstração)

O escore acima é o que o detector entregou. Ele não é probabilidade de autoria e este laudo não o converte em probabilidade de autoria.

## 2. Perfil do texto

- Gênero declarado: resumo acadêmico; idioma: português do Brasil; condição declarada: humano, sem assistência de IA declarada
- Extensão: 328 palavras em 10 frases (faixa de 300 a 799 palavras)
- Comprimento médio da frase: 32,8 palavras (desvio-padrão 9,7)
- Diversidade lexical (MTLD): 127,2
- Método do perfil: expressões regulares (biblioteca padrão do Python)

O perfil serve apenas para localizar o texto num estrato da base (grupo de textos comparáveis) e avisar quando ele está fora do domínio dela. Perfil não é veredito: texto formal e previsível também é escrito por pessoas.

## 3. Evidência em textos comparáveis

- Estrato usado: detector, idioma, gênero, faixa de palavras e condição iguais aos do caso
- Textos humanos de referência marcados pelo detector: 3 de 120 (2,5%; margem de incerteza de 95%: 0,9% a 7,1%)
- Aplicabilidade a este perfil: alta
- Versões do detector nas medições: demo-1.0
- Observação da base: MEDIÇÃO SINTÉTICA de demonstração, valor inventado com semente fixa. Não descreve detector real e não pode fundamentar decisão. O hash_texto é fictício, derivado do identificador sintético da linha, e não corresponde a texto nenhum.
- Comparação com o resultado deste caso: entre os textos humanos de referência com escore bruto guardado, 0 de 120 tiveram escore maior ou igual ao observado (0,0%; margem de incerteza de 95%: 0,0% a 3,1%). É a frequência de escores tão altos quanto este entre textos humanos comparáveis, não a probabilidade de este texto ser humano. Esta comparação usa o resultado específico do caso; o nível de cautela usa a taxa de falso alarme no limiar de alarme definido na base.

## 4. Nível de cautela com o alerta

**Alto**

O alerta é pouco confiável neste perfil e não deve fundamentar nenhuma medida contra o estudante.

O nível sai do limite superior do intervalo de confiança da taxa de falso alarme no estrato (Baixo até 1%, Moderado até 5%, Alto acima de 5%, sempre com pelo menos 100 textos de referência). Esses cortes são decisão institucional, não fato científico. Sensibilidade:

| Limite Baixo | Limite Moderado | Nível resultante |
| --- | --- | --- |
| 0,5% | 3,0% | Alto |
| 1,0% | 5,0% | Alto |
| 2,0% | 10,0% | Moderado |

## 5. Cenários de valor preditivo

Taxa de detecção em textos de IA pura comparáveis: 108 de 120 (90,0%; margem de incerteza de 95%: 83,3% a 94,2%). Combinando com a taxa de falso alarme do estrato, o valor preditivo do alerta depende de quantos textos avaliados são de fato de IA, que ninguém conhece numa turma concreta. Por isso, cenários:

| Se esta parcela dos textos fosse de IA | Alertas que seriam verdadeiros | Alertas que recairiam sobre humanos | Alertas verdadeiros usando o limite superior do falso alarme |
| --- | --- | --- | --- |
| 2% | 42,4% | 57,6% | 20,6% |
| 10% | 80,0% | 20,0% | 58,5% |
| 30% | 93,9% | 6,1% | 84,5% |

Leitura: mesmo com detector razoável, se poucos trabalhos forem de IA, uma fatia grande dos alertas recai sobre quem escreveu o próprio texto. A última coluna usa o limite superior da taxa de falso alarme com a taxa de detecção medida. Cenário não é estimativa da turma.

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
