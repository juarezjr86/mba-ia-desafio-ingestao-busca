# Aprendizado: RAG — Recuperação e Geração com Documentos Próprios

> Este documento explica o **porquê** de cada etapa do pipeline de busca semântica em `src/search.py`.
> O código mostra *o que* fazer. Este documento mostra *por que* fazemos dessa forma — e o que
> aconteceria de errado se fizéssemos diferente.
>
> **Estrutura RAG:** Este documento cobre a etapa de **RECUPERAÇÃO** (Retrieval). A etapa de
> **GERAÇÃO** (como a LLM usa os chunks recuperados para compor a resposta) será adicionada
> na Fase 4 — veja `docs/LEARNING-rag.md` após a conclusão da Fase 4.

---

## 1. O que é RAG?

### A analogia do advogado e a biblioteca

Imagine um advogado que precisa defender um cliente. Ele poderia argumentar com base apenas
na sua memória de anos de faculdade — mas seria arriscado. Em vez disso, antes de entrar no
tribunal, ele vai à biblioteca buscar os artigos de lei, jurisprudências e precedentes
**específicos** para aquele caso. Só então monta sua defesa com base **naqueles documentos
concretos**, não em sua memória geral.

O RAG funciona da mesma forma com LLMs:

> **RAG (Retrieval-Augmented Generation) = Recuperação + Geração.**
> Antes de gerar uma resposta, o sistema *recupera* os trechos de documentos mais relevantes
> para a pergunta — e então a LLM gera a resposta com base **naquele contexto específico**,
> não apenas no que aprendeu durante o treinamento.

### O problema que o RAG resolve

Uma LLM como o GPT ou o Gemini "sabe" coisas — mas apenas o que estava em seu conjunto de
treinamento, com data de corte fixa. Ela não conhece:

- O manual interno da sua empresa
- O PDF que você acabou de fazer upload
- Os documentos gerados após o treinamento do modelo

RAG resolve isso: em vez de tentar "ensinar" a LLM (o que exigiria re-treinamento custoso),
você simplesmente **fornece os trechos relevantes como contexto** na hora de fazer a pergunta.
A LLM lê esses trechos e responde com base neles.

### As duas etapas do RAG

```
Pergunta do usuário
        │
        ▼
┌─── RECUPERAÇÃO ──────────────────────────────────────────────────┐
│  1. Converter a pergunta em vetor (embedding)                    │
│  2. Buscar os k chunks mais similares no banco de vetores        │
│  3. Retornar os trechos de texto relevantes                      │
└──────────────────────────────────────────────────────────────────┘
        │
        ▼  (chunks recuperados)
┌─── GERAÇÃO ──────────────────────────────────────────────────────┐
│  4. Montar um prompt: "Com base nesses trechos, responda: ..."   │
│  5. Enviar o prompt + chunks para a LLM                          │
│  6. A LLM gera uma resposta fundamentada nos documentos          │
└──────────────────────────────────────────────────────────────────┘
```

Este documento cobre as etapas 1, 2 e 3 (recuperação). A Fase 4 cobrirá 4, 5 e 6 (geração).

---

## 2. Por que busca semântica e não SQL?

### A limitação da busca por palavras-chave

Imagine que você tem um banco de dados com o texto de um manual de estoque e quer encontrar
trechos sobre custos. Com SQL tradicional:

```sql
SELECT * FROM documentos WHERE texto LIKE '%custo%';
```

Esse comando só retorna linhas que contêm a palavra exata "custo". Se o trecho usa "valor",
"preço", "despesa" ou "investimento" — mesmo falando sobre o mesmo conceito — a busca não
encontra nada.

### O que a busca semântica faz diferente

A busca semântica não procura palavras — procura **significados**. Ela é como um bibliotecário
que entende o tema da sua pergunta:

> **Analogia:** É como buscar por "cachorro" e encontrar resultados sobre "cão", "pet" e
> "animal doméstico" — o sistema entende que são semanticamente equivalentes, mesmo que as
> palavras sejam diferentes.

Quando você faz a query `"quanto custa?"`, o sistema encontra chunks que contêm "valor",
"preço", "investimento" — porque esses textos vivem na mesma região do espaço semântico
que a sua pergunta, mesmo sem compartilhar nenhuma palavra em comum.

---

## 3. Como os embeddings permitem busca semântica?

### A analogia das coordenadas GPS

O GPS atribui coordenadas (latitude, longitude) a locais físicos. Dois lugares próximos têm
coordenadas parecidas. Os embeddings fazem o mesmo com **significados**:

> **Embeddings são coordenadas no espaço semântico.** Dois textos com significado parecido
> têm coordenadas parecidas. Dois textos sem relação têm coordenadas distantes.

O modelo `gemini-embedding-001` converte qualquer texto em um vetor de **768 números**. Esses
números são as "coordenadas" do significado daquele texto em um espaço de 768 dimensões.

### O que acontece durante a busca

1. Na **ingestão** (Fase 2): cada chunk do PDF foi convertido em coordenadas de 768 números
   e armazenado no banco de dados com o índice HNSW.

2. Na **busca** (Fase 3): sua query também é convertida para as mesmas coordenadas (usando
   o MESMO modelo — isso é crítico). O sistema então encontra quais chunks armazenados estão
   mais próximos da sua query no espaço de 768 dimensões.

```python
# src/search.py — os dois passos em código:
embeddings = GoogleGenerativeAIEmbeddings(model="gemini-embedding-001")  # mesmo modelo!
results = vector_store.similarity_search_with_score(query, k=10)
```

---

## 4. O que é distância coseno?

### A analogia dos ponteiros

Imagine dois ponteiros (vetores) saindo do mesmo ponto de origem. A **distância coseno** mede
o **ângulo** entre eles — não o comprimento de cada ponteiro, apenas a direção.

```
          ponteiro A (query)
         /
        /  ← ângulo pequeno = distância baixa = significados similares
       /______________________ ponteiro B (chunk relevante)

vs.

ponteiro A (query)
|
|
|  ← ângulo 90° = distância 1.0 = sem relação semântica
|_________________________ ponteiro B (chunk não relacionado)
```

| Ângulo entre os vetores | Distância coseno | Interpretação |
|------------------------|------------------|---------------|
| 0° (mesma direção) | 0.00 | Significado idêntico |
| 45° | ~0.29 | Muito similar |
| 90° (perpendicular) | 1.00 | Sem relação semântica |
| 180° (direções opostas) | 2.00 | Significados opostos |

### IMPORTANTE: distância, não similaridade

O método `similarity_search_with_score` tem um nome confuso: apesar de "similarity" no nome,
ele retorna **DISTÂNCIA** — não um score de similaridade. Isso é contra-intuitivo:

- **Similaridade:** quanto maior, melhor. Score 0.95 = muito similar.
- **Distância coseno:** quanto menor, melhor. Score 0.15 = muito similar.

Um resultado com distância `0.15` é excelente. Um com `0.90` provavelmente não é relevante.

### Interpretação prática das distâncias

| Distância retornada | Interpretação |
|---------------------|---------------|
| 0.00 – 0.30 | Muito similar — resposta provavelmente aqui |
| 0.30 – 0.60 | Moderadamente similar |
| 0.60 – 1.00 | Pouco similar |
| > 1.00 | Provavelmente não relevante |

### Por que coseno e não distância L2 (Euclidiana)?

A distância L2 (linha reta entre dois pontos) mede o **comprimento** entre os vetores. Isso
cria um problema: um chunk curto (200 chars) e um chunk longo (1.000 chars) sobre o mesmo
tema terão vetores com comprimentos muito diferentes, resultando em grande distância L2 —
mesmo sendo semanticamente equivalentes.

A distância coseno mede apenas a **direção** (ângulo), ignorando o comprimento. Isso torna
a comparação justa entre chunks de tamanhos diferentes, que é exatamente o caso em um PDF
com seções de tamanho irregular.

---

## 5. Por que k=10?

### O tradeoff do número de resultados

Quanto chunks recuperar? Não existe resposta única — depende da aplicação. Mas há uma
lógica clara no tradeoff:

**k muito pequeno (k=1, k=3):**
- Risco de perder respostas multi-parte. Uma pergunta sobre "fechamento de estoque" pode ter
  a resposta distribuída em 3 ou 4 chunks adjacentes. Com k=3, você talvez pegue só parte
  do procedimento.
- A LLM responde com informação incompleta.

**k muito grande (k=50):**
- Envia ~50.000 caracteres para a LLM em cada pergunta.
- Aumenta o custo da API (LLMs cobram por token enviado).
- Aumenta a latência (mais texto para processar).
- Risco de ultrapassar o limite da janela de contexto do modelo.
- A LLM recebe tanto texto irrelevante que pode se "confundir" sobre o que é importante.

**k=10 — o tradeoff adotado:**
```
k=10 × 1.000 chars por chunk = ~10.000 chars de contexto
```
Isso cobre respostas multi-parte (até 10 seções do PDF) sem sobrecarregar a LLM. É o ponto
de equilíbrio padrão em sistemas RAG para documentos de tamanho médio.

> **Atenção:** o padrão do LangChain é `k=4`. Se você não passar `k=10` explicitamente, a
> busca retornará apenas 4 resultados — metade do esperado.

---

## 6. Como o search.py conecta ao banco existente?

### Visão geral do que acontece

1. **`load_dotenv()`** — carrega as credenciais do arquivo `.env` (GOOGLE_API_KEY,
   POSTGRES_USER, POSTGRES_PASSWORD, etc.) para as variáveis de ambiente.

2. **`GoogleGenerativeAIEmbeddings(model="gemini-embedding-001")`** — instancia o mesmo
   modelo usado em `ingest.py`. Crítico: modelos diferentes geram dimensões diferentes,
   tornando os vetores incompatíveis.

3. **`PGVector(embeddings=..., collection_name=..., connection=...)`** — abre uma conexão
   de LEITURA para a coleção existente. Diferente de `from_documents()`, o construtor não
   apaga nem reescreve nada — apenas conecta ao que já existe.

4. **`similarity_search_with_score(query, k=10)`** — o índice HNSW faz o trabalho pesado:
   encontra os 10 vetores mais próximos da query em milissegundos, mesmo com milhares de
   chunks armazenados.

### Erro clássico: confundir construtor com from_documents()

```python
# ERRADO — apagaria todos os vetores do banco!
vector_store = PGVector.from_documents(
    documents=[],          # lista vazia, mas o dano já está feito:
    embedding=embeddings,  # pre_delete_collection apaga tudo primeiro
    connection=CONNECTION_STRING,
    collection_name=COLLECTION_NAME,
    pre_delete_collection=True,
)

# CORRETO — só conecta, não modifica nada
vector_store = PGVector(
    embeddings=embeddings,
    collection_name=COLLECTION_NAME,
    connection=CONNECTION_STRING,
)
```

---

## 7. A etapa de GERAÇÃO: como a LLM responde

### A analogia do consultor e o briefing

Imagine que você contratou um consultor especialista para responder perguntas sobre os
contratos da sua empresa. Antes de entrar na sala de reunião, você entrega a ele um **briefing**
— um conjunto de documentos selecionados que contêm as informações relevantes para aquela
reunião. O consultor então responde com base **naquele briefing específico**, não em sua
memória geral de outros projetos.

Os chunks recuperados na etapa de RECUPERAÇÃO são exatamente esse briefing. A LLM é o
consultor. O prompt é a instrução de como usar o briefing.

### O pipeline completo do RAG em `src/chat.py`

Retomando o diagrama da Seção 1, a etapa de GERAÇÃO é composta pelos passos 4, 5 e 6:

```
PERGUNTA DO USUÁRIO: "Quais são os prazos de entrega?"
        │
        ▼
┌─── RECUPERAÇÃO (search.py / início do chat.py) ──────────────────┐
│  1. vectorizar query → gemini-embedding-001 → vetor de 768 dims  │
│  2. buscar k=10 chunks mais similares no pgvector (índice HNSW)  │
│  3. retornar lista de (Document, distância)                       │
└──────────────────────────────────────────────────────────────────┘
        │ chunks recuperados
        ▼
┌─── GERAÇÃO (chat.py SEÇÃO 4) ─────────────────────────────────────┐
│  4. montar contexto: "\n\n".join([doc.page_content for doc, _])   │
│  5. construir prompt: CONTEXTO + REGRAS + EXEMPLOS + PERGUNTA     │
│  6. llm.invoke(prompt) → AIMessage → .content → texto final      │
└──────────────────────────────────────────────────────────────────┘
        │
        ▼
RESPOSTA: "Os prazos de entrega são ..."
```

### Passo a passo do código em `chat.py` (SEÇÃO 4)

```python
# PASSO 4: recuperar chunks + montar contexto
chunks = vector_store.similarity_search_with_score(pergunta, k=K)
contexto = "\n\n".join([doc.page_content for doc, _ in chunks])

# PASSO 5: construir o prompt completo
prompt = f"""CONTEXTO:
{contexto}

REGRAS:
...
PERGUNTA DO USUÁRIO:
{pergunta}
..."""

# PASSO 6: chamar a LLM e extrair o texto da resposta
resposta = llm.invoke(prompt)   # retorna AIMessage (objeto LangChain)
print(f"RESPOSTA: {resposta.content}")  # .content extrai só o texto
```

### Por que ChatOpenAI e não Google Gemini para geração?

Este projeto usa **dois modelos diferentes com funções distintas**:

| Etapa | Modelo | API | Por quê |
|-------|--------|-----|---------|
| Embeddings (ingestão + busca) | `gemini-embedding-001` | Google Gemini | Gera vetores de 768 dims — todos os scripts devem usar o mesmo modelo |
| Geração (resposta em linguagem natural) | `gpt-5-nano` | OpenAI | Especificação do trabalho exige OpenAI para a LLM — separação arquitetural deliberada |

Essa separação não é arbitrária. O spec do trabalho demonstra propositalmente que você pode
combinar componentes de diferentes provedores — usando o melhor de cada um para cada função.

### Por que `temperature=0`?

O parâmetro `temperature` controla o **grau de aleatoriedade na escolha de palavras** pela LLM:

```python
llm = ChatOpenAI(model="gpt-5-nano", temperature=0)
```

| temperature | Comportamento | Quando usar |
|------------|---------------|-------------|
| `0` | Determinístico — sempre escolhe a palavra mais provável | Q&A baseado em documentos (nosso caso) |
| `0.3–0.7` | Moderadamente criativo | Resumos, reescrita |
| `0.9–1.0` | Muito criativo, imprevisível | Brainstorming, escrita criativa |

Para um sistema de perguntas e respostas **fundamentado em documentos**, `temperature=0` é
obrigatório: mais aleatoriedade = mais risco de a LLM "inventar" algo além do CONTEXTO.
Determinismo máximo alinha com a regra "Nunca invente ou use conhecimento externo".

---

## 8. O que é engenharia de prompt?

### A definição sem jargão

> **Engenharia de prompt** é a arte de escrever instruções para uma LLM de forma que ela
> execute exatamente o comportamento desejado — nem mais, nem menos.

Uma LLM não tem "intenções". Ela gera o texto mais provável dado o contexto de entrada. A
engenharia de prompt é o trabalho de montar esse contexto de entrada de forma que o texto
mais provável seja também o texto correto.

### As 4 partes do prompt template em `chat.py`

O template usado no trabalho tem quatro seções com funções distintas:

```
┌──────────────────────────────────────────────────────────────────┐
│  CONTEXTO:                                                        │
│  {chunks recuperados do pgvector}                                 │
│  → Fornece a evidência. A LLM é instruída a responder SOMENTE    │
│    com base nesse bloco. Sem CONTEXTO, não há aterramento.       │
├──────────────────────────────────────────────────────────────────┤
│  REGRAS:                                                          │
│  - Responda somente com base no CONTEXTO.                        │
│  - Se não estiver no CONTEXTO, use a frase de fallback.          │
│  - Nunca invente ou use conhecimento externo.                    │
│  → Define as restrições comportamentais. São as "leis" que       │
│    a LLM deve seguir nesta interação.                            │
├──────────────────────────────────────────────────────────────────┤
│  EXEMPLOS DE PERGUNTAS FORA DO CONTEXTO:                         │
│  Pergunta: "Qual é a capital da França?"                         │
│  Resposta: "Não tenho informações necessárias..."                │
│  → (repetido 3 vezes com perguntas diferentes)                   │
│  → Demonstra o comportamento esperado — não apenas descreve.     │
├──────────────────────────────────────────────────────────────────┤
│  PERGUNTA DO USUÁRIO:                                             │
│  {pergunta digitada no REPL}                                      │
│  → A pergunta real a ser respondida, separada do restante.       │
└──────────────────────────────────────────────────────────────────┘
```

### Por que REGRAS sozinho não é suficiente — a função dos EXEMPLOS

As REGRAS dizem à LLM o que fazer. Os EXEMPLOS **demonstram** o que fazer. Essa diferença é
crucial:

> **LLMs aprendem por padrões, não só por instruções.** Ao ver três exemplos do formato
> correto de recusa, a LLM "aprende" dentro daquele prompt que o padrão esperado de saída
> para perguntas fora do contexto é a frase específica de fallback — não uma explicação,
> não um pedido de desculpas, não uma resposta criativa.

Isso se chama **few-shot prompting** (aprendizado com poucos exemplos). É uma das técnicas
mais confiáveis de engenharia de prompt porque não depende de a LLM interpretar uma instrução
abstrata — ela simplesmente continua um padrão concreto que foi demonstrado.

Comparação com/sem exemplos:

| Abordagem | O que a LLM tende a fazer com pergunta fora do contexto |
|-----------|----------------------------------------------------------|
| Só REGRAS | "Desculpe, não possuo essa informação em meu contexto." (variável, verboso) |
| REGRAS + 3 EXEMPLOS | "Não tenho informações necessárias para responder sua pergunta." (consistente, exato) |

### Por que a frase de fallback é fixa e específica

```
"Não tenho informações necessárias para responder sua pergunta."
```

Esta frase não é arbitrária — ela é literalmente a frase que aparece no spec do trabalho.
Ao usar a mesma frase em REGRAS e nos 3 EXEMPLOS, criamos consistência que o avaliador pode
**verificar e reconhecer** quando testar o sistema com perguntas fora do domínio do PDF.

---

## 9. O que é alucinação e como o prompt a previne

### Definição: quando uma LLM inventa

> **Alucinação** é quando uma LLM gera texto que soa confiante e coerente, mas que é
> factualmente incorreto ou inventado — ela "alucina" informações que não existem.

O termo vem da psicologia: uma alucinação é perceber algo que não está lá. Com LLMs, o
fenômeno é análogo: a LLM "percebe" (gera) informação que não está nos fatos.

### Por que LLMs alucinam

Para entender, lembre como uma LLM é treinada:

1. Ela leu bilhões de textos da internet.
2. Aprendeu a prever "qual é a próxima palavra mais provável dado o contexto anterior".
3. Esse processo a torna excelente em gerar texto fluente e coerente.
4. **Mas ela não tem consciência de "o que eu sei vs. o que eu não sei".**

Quando você pergunta algo que a LLM não sabe com certeza, ela não diz "não sei" — ela gera
a **sequência de palavras mais provável para parecer uma resposta**. Isso resulta em texto
confiante, bem escrito, e potencialmente completamente errado.

> **Analogia:** É como um colaborador novo que, ao ser perguntado sobre um processo que não
> conhece, inventa uma resposta plausível em vez de admitir que não sabe — porque foi
> treinado (no trabalho) que "não sei" é socialmente inadequado.

### O mecanismo de prevenção: o bloco CONTEXTO + REGRAS

```python
# O prompt injeta os chunks recuperados como "evidência oficial"
prompt = f"""CONTEXTO:
{contexto}   ← os 10 chunks mais relevantes do PDF

REGRAS:
- Responda somente com base no CONTEXTO.   ← redireciona para a evidência
- Nunca invente ou use conhecimento externo.   ← proíbe explicitamente a alucinação
"""
```

O mecanismo funciona em dois níveis:

1. **CONTEXTO fornece a fonte de verdade:** a LLM recebe os trechos relevantes do documento
   como "matéria-prima" da resposta. Em vez de recorrer à memória de treinamento, ela
   trabalha com texto concreto que está na janela de contexto.

2. **REGRAS instrui a usar somente essa fonte:** sem essa instrução, a LLM poderia combinar
   o CONTEXTO com conhecimento geral de forma não transparente.

### O que acontece SEM o bloco REGRAS

Imagine um prompt simples sem nenhuma instrução de aterramento:

```python
# Prompt FRACO — sem REGRAS
prompt = f"Com base neste texto:\n{contexto}\n\nResponda: {pergunta}"
```

Com esse prompt, a LLM poderia:
- Responder com base no contexto E adicionar informações do treinamento
- Responder perguntas fora do domínio do PDF com conhecimento geral
- Dar uma resposta confiante mas incorreta quando o contexto é insuficiente

O bloco REGRAS — especialmente "Nunca invente ou use conhecimento externo" — fecha essa
brecha ao tornar explícita a restrição que a LLM deve respeitar.

### Limitação importante: não é 100% à prova de falhas

O prompt REGRAS reduz drasticamente as alucinações, mas não as elimina completamente. LLMs
muito capazes podem ocasionalmente ignorar as instruções, especialmente quando:
- O CONTEXTO contém informações parcialmente relevantes que "tentam" a LLM a completar lacunas
- A pergunta é muito similar a algo do treinamento

Esta é a abordagem padrão em sistemas RAG de produção — é eficaz o suficiente para a grande
maioria dos casos de uso de Q&A sobre documentos. Para aplicações críticas (medicina, direito),
técnicas adicionais como verificação de citações ou RLHF são empregadas.

---

## 10. RAG vs Fine-tuning: quando usar cada um

### O que é fine-tuning

> **Fine-tuning** é o processo de re-treinar um modelo de linguagem pré-existente em um
> conjunto de dados específico do domínio, ajustando permanentemente os **pesos** do modelo
> para que ele "internalize" esse conhecimento.

Em outras palavras: você pega um modelo como o GPT-4 e o treina novamente com os documentos
da sua empresa para que ele "aprenda" esse conteúdo — mas esse aprendizado fica gravado nos
pesos do modelo, não em um banco de vetores.

### Tabela de decisão: RAG vs Fine-tuning

| Critério | RAG (este projeto) | Fine-tuning |
|----------|--------------------|-------------|
| **Custo** | Baixo — apenas chamadas de API por query | Alto — horas de GPU + armazenamento do modelo treinado |
| **Dataset necessário** | Nenhum — apenas os documentos originais | Centenas a milhares de exemplos rotulados (pergunta → resposta correta) |
| **Atualização do conhecimento** | Fácil — re-ingere o documento atualizado | Difícil — requer re-treinamento completo do modelo |
| **Transparência** | Alta — o CONTEXTO enviado é visível e auditável | Baixa — os pesos treinados são uma caixa-preta |
| **Escala de documentos** | Adequado para documentos pequenos/médios | Vantagem com volumes massivos de dados estruturados |
| **Quando usar** | Documentos próprios + perguntas dinâmicas + conhecimento que muda | Estilo/formato muito específico + domínio altamente especializado com dados abundantes + comportamento que não muda |

### Por que este trabalho usa RAG e não fine-tuning

Três razões estruturais:

1. **O documento é a fonte de verdade, não dado de treinamento.**
   Fine-tuning modifica os pesos do modelo para que ele "lembre" o conteúdo. RAG mantém o
   documento como fonte e o consulta em tempo real. Para um sistema de Q&A sobre um PDF
   específico, consultar o original é mais confiável do que depender de o modelo ter
   "memorizado" corretamente.

2. **As perguntas são dinâmicas e desconhecidas antecipadamente.**
   Fine-tuning é mais eficaz quando você sabe quais tipos de pergunta o modelo receberá e
   tem exemplos de respostas corretas. Em um sistema de Q&A aberto, as perguntas são
   imprevisíveis — exatamente o caso de uso onde RAG brilha.

3. **O pipeline inteiro é compreensível passo a passo.**
   Para fins de avaliação acadêmica, cada decisão do sistema pode ser explicada e verificada:
   a query virou vetor (passo 1), encontrou esses chunks (passo 2), montou este prompt (passo 3),
   a LLM respondeu com base nele (passo 4). Com fine-tuning, a caixa-preta dos pesos treinados
   torna essa auditoria impossível.

> **Resumo:** RAG é a escolha certa quando o conhecimento vive em documentos, muda com
> frequência, e precisa ser transparente e auditável. Fine-tuning é a escolha certa quando
> você precisa que o modelo adote um estilo, formato ou comportamento específico — e tem
> dados de treinamento suficientes para isso.

---

*Documento criado: 2026-03-18 (Fase 3 — Recuperação)*
*Atualizado: 2026-03-18 (Fase 4 — Geração: seções 7-10 adicionadas)*
