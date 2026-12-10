# Azure Speech & Language Lab

Laboratório da formação Microsoft Azure AI-900 Fundamentals da DIO. O projeto explora como uma transcrição automática se torna a entrada de um serviço de análise de texto, usando três comentários fictícios sobre treinamento e integração.

## Entradas

Os textos foram escritos para este exercício e sintetizados localmente com a voz Microsoft Maria Desktop em português do Brasil. Os áudios são WAV PCM de 16 bits, mono, 16 kHz. Cada caso tem um rótulo de sentimento esperado definido antes da análise. [Textos e rótulos](inputs/casos.json)

| Caso | Áudio | Duração | Sentimento esperado |
|---|---|---:|---|
| Positivo | [WAV](inputs/positivo.wav) | 10,44 s | Positivo |
| Misto | [WAV](inputs/misto.wav) | 11,31 s | Misto |
| Negativo | [WAV](inputs/negativo.wav) | 10,53 s | Negativo |

## Transcrição no Azure Speech

O recurso `speech-dio-gsasr`, em East US, foi provisionado em Free F0 no grupo `rg-dio-speech-language`. Foram enviadas três requisições de áudio curto com idioma `pt-BR` e formato de resposta detalhado. Todas retornaram HTTP 200 e `RecognitionStatus: Success`. [Respostas por caso](output/) · [Transcrições e métricas](output/transcricoes.json)

| Caso | Edições / palavras de referência | WER |
|---|---:|---:|
| Positivo | 0 / 18 | 0,00% |
| Misto | 1 / 19 | 5,26% |
| Negativo | 0 / 19 | 0,00% |
| Total ponderado | 1 / 56 | 1,79% |

O WER usa distância de edição por palavra sobre o texto de exibição, com normalização Unicode NFC, letras minúsculas e pontuação descartada. A única edição foi a representação de `duas` como `2`. A mensuração literal contabiliza a troca, embora a quantidade e o sentido da frase tenham sido preservados.

## Análise no Azure Language

O recurso `language-dio-gsasr` foi provisionado em Free F0, em East US, no mesmo grupo dedicado. Em 10/12/2026, foram feitas duas chamadas à API Analyze Text (`2024-11-01`), uma para sentimento e outra para frases-chave. Cada chamada retornou HTTP 200 e seis documentos sem erros, três de referência e três transcritos. [Resposta de sentimento](output/language-SentimentAnalysis.json) · [Resposta de frases-chave](output/language-KeyPhraseExtraction.json)

| Caso | Sentimento esperado | Rótulo da referência e da transcrição | Confiança no rótulo | Frases-chave em ambas as versões |
|---|---|---|---:|---|
| Positivo | Positivo | Positivo | 1,00 | integração, orientações, treinamento, equipe, perguntas |
| Misto | Misto | Negativo | 0,93 | integração, material, acesso, plataforma, equipe, problema |
| Negativo | Negativo | Negativo | 1,00 | inscrição, sistema, treinamento, progresso, falta, suporte |

A transcrição manteve o rótulo geral e as frases-chave nos três pares. No caso misto, a frase “A equipe resolveu o problema rapidamente.” recebeu rótulo negativo. O escore negativo dessa frase mudou de 0,87 na referência para 0,85 na transcrição, embora a frase tenha permanecido igual. O serviço recebeu o documento completo em cada chamada. O teste registra a diferença e não permite atribuir sua causa.

## Aprendizados e limites

- O WER literal ajuda a localizar diferenças, inclusive quando a transcrição muda só a forma de escrever um número.
- Frases-chave identificam tópicos. No caso misto, palavras como “plataforma” e “problema” ajudam a localizar o assunto, mas uma pessoa ainda precisa ler o comentário para entender o elogio e a crítica.
- O escore de confiança do serviço não representa concordância humana. O caso misto teve confiança de 0,93 no rótulo negativo apesar do rótulo esperado definido para o exercício.
- São três amostras fictícias de uma única voz sintética. Para avaliar uso real, seria necessário testar mais falantes, sotaques, condições de áudio e textos rotulados de forma independente.

## Reprodução

1. Crie recursos individuais de Speech e Language na camada Free F0. Use a região correspondente ao endpoint de Speech. A análise de texto usa apenas recursos pré-configurados.
2. Configure `SPEECH_ENDPOINT`, `SPEECH_KEY`, `LANGUAGE_ENDPOINT` e `LANGUAGE_KEY` como variáveis de ambiente da sessão local. Use os endpoints HTTPS e preserve as credenciais fora dos arquivos.
3. Execute `python scripts/executar.py tudo`. Também é possível rodar `python scripts/executar.py speech` e depois `python scripts/executar.py language`. Os áudios já estão na pasta `inputs/`.
4. Revise as respostas JSON em `output/`, as métricas em `output/transcricoes.json` e as divergências entre o texto original e o texto reconhecido. Os experimentos deste repositório foram executados pelas APIs dos serviços.

## Referências

- [Microsoft Learn · prática de Speech](https://microsoftlearning.github.io/AI-900-AIFundamentals/instructions/04a-recognize-synthesize-speech.html)
- [Microsoft Learn · prática de análise de texto](https://microsoftlearning.github.io/AI-900-AIFundamentals/instructions/04-module-04.html)
- [Speech · API REST para áudio curto](https://learn.microsoft.com/pt-br/azure/ai-services/speech-service/rest-speech-to-text-short)
- [Language · API REST Analyze Text](https://learn.microsoft.com/en-us/rest/api/language/analyze-text/analyze-text/analyze-text?view=rest-language-analyze-text-2024-11-01)
