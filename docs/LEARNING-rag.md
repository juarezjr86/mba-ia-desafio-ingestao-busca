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

## Nota sobre a continuação deste documento

Este documento cobre a etapa de **RECUPERAÇÃO** do RAG — como a query vira vetor, como
os chunks mais similares são encontrados, e como interpretar as distâncias coseno retornadas.

A etapa de **GERAÇÃO** — como a LLM usa esses chunks para compor uma resposta coerente,
como montar o prompt, como evitar alucinações — está documentada na Fase 4.
Após a conclusão da Fase 4, este arquivo será expandido com a seção de Geração.

---

*Documento criado na Fase 3 — Busca Semântica.*
*Última atualização: Fase 3, Plano 01.*
*Referências: `src/search.py`, `src/ingest.py`, `docs/LEARNING-ingestion.md`*
