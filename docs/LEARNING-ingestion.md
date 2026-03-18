# Aprendizado: Pipeline de Ingestão de PDF

> Este documento explica o **porquê** de cada etapa do pipeline de ingestão de PDF em `src/ingest.py`.
> O código mostra *o que* fazer. Este documento mostra *por que* fazemos dessa forma — e o que
> aconteceria de errado se fizéssemos diferente.

---

## 1. O que é um Objeto Document?

### A analogia do contêiner de carga

Antes do LangChain processar um PDF, ele converte cada página em um objeto chamado `Document`.
Por que? Pense em um contêiner de carga padronizado:

> **Como um contêiner de carga padronizado** — o conteúdo muda (PDF, Word, HTML), mas a forma
> é sempre a mesma, então o guindaste (splitter), o navio (embedder) e o porto (vector store)
> não precisam se preocupar com o que está dentro.

Sem o objeto `Document`, cada etapa do pipeline precisaria saber *de onde veio* o texto:
"isso veio de um PDF, então preciso usar PyMuPDF para ler". Com o `Document`, não importa a
origem — todas as etapas falam a mesma "língua".

### Os dois campos do Document

Todo objeto `Document` tem exatamente dois campos:

```python
document.page_content  # o texto extraído (o que realmente interessa)
document.metadata      # informações sobre a origem do texto
```

### Exemplo real deste projeto

Após carregar `pdf/Fechamento de estoque.pdf`, cada página vira um `Document` com metadata assim:

```python
{
    'source': 'pdf/Fechamento de estoque.pdf',
    'page': 0,
    'page_label': '1',
    'total_pages': 5,
    'start_index': 0,
    'title': 'MANUAL PROTHEUS'
}
```

Esses campos de metadata são preservados ao longo de **todo o pipeline**. Quando o vetor
final é armazenado no PostgreSQL, o metadata viaja junto — permitindo que a busca semântica
devolva não apenas o texto, mas também "de qual página e arquivo isso veio".

---

## 2. Por que RecursiveCharacterTextSplitter?

### O problema da divisão ingênua

Um PDF raramente tem texto de comprimento uniforme por página. Uma página pode ter 3.000
caracteres de texto denso, outra pode ter 200. Se simplesmente cortarmos em pedaços de 1.000
caracteres no caractere exato, frequentemente vamos:

- Cortar uma palavra no meio: `"transfe"` / `"rência"`
- Cortar uma frase no meio de um conceito importante
- Perder completamente o contexto de uma informação-chave

### O editor cuidadoso vs. a guilhotina

- **CharacterTextSplitter** é a guilhotina: corta exatamente no caractere 1.000, não importa
  o que estiver lá. Rápido, previsível, e frequentemente destrutivo para o sentido do texto.

- **RecursiveCharacterTextSplitter** é o editor cuidadoso: tenta preservar unidades de
  significado usando uma hierarquia de separadores:

```python
# Ordem de tentativa (do mais preferível ao último recurso):
["\n\n", "\n", " ", ""]
# 1. Tenta dividir por parágrafo (\n\n)
# 2. Se não couber, divide por linha (\n)
# 3. Se não couber, divide por palavra (espaço)
# 4. Só como último recurso, corta no meio de uma palavra ("")
```

### Por que chunk_size=1000?

1.000 caracteres equivalem aproximadamente a um parágrafo de texto — específico o suficiente
para responder uma pergunta sem precisar de contexto externo, mas grande o suficiente para
carregar significado por conta própria. Um chunk muito pequeno (ex: 200 caracteres) pode ser
uma frase solta sem contexto. Um chunk muito grande (ex: 5.000 caracteres) retorna texto
demais para a LLM processar com precisão.

### Por que chunk_overlap=150?

Imagine uma informação importante que começa no caractere 980 de um chunk e termina no
caractere 30 do chunk seguinte. Sem overlap, essa informação ficaria partida entre dois chunks,
e nenhum deles teria o contexto completo.

Com 150 caracteres de overlap (aproximadamente uma frase completa), os 150 caracteres finais
de cada chunk são copiados para o início do próximo. A informação na fronteira aparece em
ambos os chunks — garantindo que pelo menos um deles a contenha completa.

```
Chunk 1: [============================| overlap |]
Chunk 2:                         [| overlap |============================]
```

---

## 3. O que são Embeddings?

### A Analogia do GPS

O GPS atribui coordenadas (latitude, longitude) a locais físicos. Dois lugares próximos têm
coordenadas parecidas. Os embeddings fazem o mesmo com **significados**:

> **Os embeddings atribuem coordenadas (centenas de números) a significados. Dois textos com
> significado parecido têm coordenadas parecidas.**

Por que isso habilita a busca semântica? Quando você faz uma pergunta, o sistema converte a
pergunta em suas próprias coordenadas e busca no banco os vetores com "coordenadas mais
próximas" — ou seja, os textos com significados mais próximos da sua pergunta.

### A Analogia do Arquivo

Imagine um arquivo físico de documentos:

- **Busca por palavra-chave** é como um arquivo organizado em ordem alfabética: "carro" e
  "automóvel" ficam em gavetas diferentes (letras C e A). Se você buscar "automóvel", não
  encontrará documentos que usam apenas a palavra "carro".

- **Busca semântica por embeddings** é como um arquivo organizado por *tema*: "carro",
  "automóvel" e "veículo" ficam todos na mesma gaveta, porque o modelo aprendeu que esses
  conceitos são equivalentes.

Isso é por que alguém pode pesquisar `"fechamento de período"` e encontrar chunks que contêm
`"encerramento do mês"` — mesma região de coordenadas no espaço de embeddings.

### Detalhes Técnicos do Modelo Usado

Este projeto usa `GoogleGenerativeAIEmbeddings(model="gemini-embedding-001")` da biblioteca
`langchain-google-genai`.

```python
# src/ingest.py — como o modelo é instanciado
embeddings = GoogleGenerativeAIEmbeddings(model=EMBEDDING_MODEL)
# onde EMBEDDING_MODEL = "gemini-embedding-001"
```

Propriedades importantes do modelo `gemini-embedding-001`:

- **Determinístico:** o mesmo texto sempre produz o mesmo vetor. Isso garante que ao buscar,
  a pergunta convertida em vetor seja comparável aos vetores armazenados na ingestão.

- **Dimensões fixas:** o número de dimensões do vetor é uma propriedade do modelo, não algo
  que escolhemos. O `gemini-embedding-001` usa 768 dimensões por padrão.

- **As dimensões não são interpretáveis:** o valor do número na posição 42 do vetor não
  significa "contém a palavra banco". O modelo aprendeu internamente como distribuir o
  significado nessas dimensões durante o treinamento.

**Atenção crítica:** O modelo de embedding usado na **ingestão** deve ser o **mesmo** usado
na **busca**. Se `ingest.py` usa `gemini-embedding-001` e `search.py` usar outro modelo,
os vetores serão incompatíveis — como tentar comparar coordenadas GPS com coordenadas de um
mapa de metrô. Os resultados da busca serão incorretos ou aleatórios.

---

## 4. Como o PGVector.from_documents() Funciona

### O que uma única chamada faz por dentro

`PGVector.from_documents()` parece uma chamada simples, mas executa um loop complexo:

```python
# O que acontece internamente para cada chunk na lista:
Para cada chunk na lista de chunks:
    1. Chama a API do Google Gemini:
       embeddings.embed_documents([chunk.page_content])
       → Retorna uma lista de 768 números (floats)

    2. Executa um INSERT no PostgreSQL:
       INSERT INTO langchain_pg_embedding
           (id, collection_id, embedding, document, cmetadata)
       VALUES
           (uuid, collection_uuid, '[0.02, -0.31, ...]'::vector,
            'texto do chunk aqui',
            '{"source": "pdf/Fechamento de estoque.pdf", "page": 0}'::jsonb)
```

O método também cria automaticamente as tabelas `langchain_pg_collection` e
`langchain_pg_embedding` se elas ainda não existirem no banco de dados.

### Por que PostgreSQL com pgVector (e não um arquivo simples)?

Depois da ingestão, todos os vetores precisam estar disponíveis para busca rápida. Por que
não simplesmente salvar em um arquivo JSON?

A extensão `pgVector` adiciona ao PostgreSQL o tipo de coluna `vector(768)` e o índice
**HNSW** (Hierarchical Navigable Small World). Esse índice é o que torna a busca rápida:

> **Sem o índice:** buscar em 10.000 chunks significaria calcular a distância da pergunta
> com todos os 10.000 vetores — O(n). Lento à medida que o dataset cresce.
>
> **Com o índice HNSW:** o banco encontra os vetores mais próximos em tempo O(log n),
> pulando a maioria dos vetores irrelevantes.

É como a diferença entre procurar uma palavra em um dicionário sem índice (lendo página por
página) e com índice (indo direto à letra correta).

### Idempotência: por que `pre_delete_collection=True` é obrigatório

**O que acontece SEM esse parâmetro:**

```
Primeira execução:  10 chunks inseridos → banco tem 10 linhas
Segunda execução:   10 chunks inseridos novamente → banco tem 20 linhas
Terceira execução:  10 chunks inseridos → banco tem 30 linhas

Resultado da busca: o mesmo chunk retorna 3 vezes nos resultados.
A LLM recebe contexto triplicado, com tokens desperdiçados em repetição.
```

**O que `pre_delete_collection=True` faz:**

Antes de inserir, apaga toda a coleção `"documents"` e a recria do zero. O banco sempre
termina com exatamente N chunks — independente de quantas vezes o script for executado.

> **É como apagar o quadro antes de escrever novamente** — não importa quantas vezes você
> rodar o script, o resultado final é sempre o mesmo.

Em computação, chamamos isso de **idempotência**: uma operação idempotente pode ser aplicada
múltiplas vezes sem mudar o resultado após a primeira aplicação.

---

## 5. Parâmetros Corretos do langchain-postgres 0.0.17

A maioria dos tutoriais online foi escrita para a versão **mais antiga** do PGVector (do
pacote `langchain-community`, descontinuado no LangChain v0.3+). Os parâmetros foram
renomeados na versão atual (`langchain-postgres`). Usar o nome errado causa um `TypeError`
silencioso ou um erro de conexão confuso — sem mensagem clara sobre o parâmetro incorreto.

| Parâmetro | Nome CORRETO (langchain-postgres) | Nome ERRADO (tutoriais antigos) |
|-----------|-----------------------------------|---------------------------------|
| String de conexão | `connection=` | `connection_string=` |
| Modelo de embeddings | `embedding=` | `embedding_function=` |
| Prefixo da string | `postgresql+psycopg://` | `postgresql+psycopg2://` |

```python
# CORRETO — como está em src/ingest.py
vector_store = PGVector.from_documents(
    documents=chunks,
    embedding=embeddings,          # nome CORRETO
    connection=CONNECTION_STRING,  # nome CORRETO
    collection_name=COLLECTION_NAME,
    pre_delete_collection=True,
)
```

---

## 6. Verificando o Resultado

Após executar `python src/ingest.py`, você pode confirmar que os dados foram armazenados
corretamente consultando o banco diretamente:

```bash
# Contar quantos chunks foram armazenados
docker exec pgvector_db psql -U user -d vectordb \
  -c "SELECT COUNT(*) FROM langchain_pg_embedding;"
# Deve retornar: 10 (para o PDF de exemplo com 5 páginas)
```

```bash
# Ver os primeiros 3 chunks: texto, página e arquivo de origem
docker exec pgvector_db psql -U user -d vectordb \
  -c "SELECT document, cmetadata->>'page', cmetadata->>'source'
      FROM langchain_pg_embedding
      LIMIT 3;"
# Mostra: texto do chunk | número da página | nome do arquivo PDF
```

A coluna `embedding` existirá mas não aparecerá legível nessas queries — ela contém o array
de 768 floats armazenado no tipo `vector(768)` do pgVector.

---

## 7. Resumo do Pipeline

O pipeline de ingestão transforma um arquivo PDF em vetores armazenados no banco de dados
em quatro passos:

1. **PyPDFLoader** converte as páginas do PDF em objetos `Document` padronizados, preservando
   metadata como número de página e nome do arquivo.

2. **RecursiveCharacterTextSplitter** divide o texto em chunks de 1.000 caracteres com 150
   de overlap, respeitando fronteiras de parágrafos e palavras.

3. **GoogleGenerativeAIEmbeddings** (`gemini-embedding-001`) converte cada chunk em um vetor
   de 768 números que representam o seu significado semântico.

4. **PGVector.from_documents()** armazena esses vetores no PostgreSQL com o índice HNSW,
   prontos para a busca semântica — sempre com `pre_delete_collection=True` para garantir
   idempotência.

---

*Documento criado na Fase 2 — Pipeline de Ingestão de PDF.*
*Última atualização: Fase 2, Plano 02.*
*Referências: `src/ingest.py`, `requirements.txt`, `docker-compose.yml`*
