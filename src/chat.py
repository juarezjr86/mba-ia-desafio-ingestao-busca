# src/chat.py
# Interface de perguntas e respostas (RAG): recupera chunks do vector store e
# usa uma LLM para gerar uma resposta fundamentada apenas no conteúdo dos PDFs.

# =============================================================================
# SEÇÃO 1 — IMPORTAÇÕES E CONFIGURAÇÃO INICIAL
# =============================================================================

import os

from dotenv import load_dotenv

# Por que load_dotenv() DEVE ser chamado ANTES de instanciar qualquer cliente de API?
# Tanto GoogleGenerativeAIEmbeddings quanto ChatOpenAI leem os.environ no exato
# momento em que o objeto é criado. Se load_dotenv() vier depois, GOOGLE_API_KEY
# e OPENAI_API_KEY ainda não existem em os.environ naquele instante — e ambos os
# clientes falharão com erro de autenticação. Carregar o .env primeiro garante
# que as variáveis estejam disponíveis antes de qualquer instanciação.
load_dotenv()

from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_openai import ChatOpenAI
from langchain_postgres import PGVector


# =============================================================================
# SEÇÃO 2 — CONSTANTES DE CONFIGURAÇÃO
# =============================================================================

# COLLECTION_NAME DEVE ser idêntico ao valor usado em src/ingest.py.
# O PGVector localiza a coleção pelo nome — nomes divergentes resultam em
# busca vazia sem mensagem de erro explícita.
COLLECTION_NAME = "documents"

# K = número de chunks recuperados por pergunta.
# k=10 ≈ 10 × 1.000 chars ≈ 10.000 chars de contexto para a LLM.
# Cobre respostas multi-parte sem sobrecarregar a janela de contexto.
# É o padrão do projeto — ver src/search.py para justificativa detalhada.
K = 10

# EMBEDDING_MODEL DEVE ser idêntico ao usado em src/ingest.py.
# gemini-embedding-001 produz vetores de 768 dimensões. Usar outro modelo
# (ex: text-embedding-3-small da OpenAI, 1536 dims) geraria vetores
# incompatíveis com os vetores armazenados — resultando em "dimension mismatch"
# ou, pior, respostas sem sentido sem nenhum erro visível.
EMBEDDING_MODEL = "gemini-embedding-001"

# Modelo do assignment. Fallback: 'gpt-4o-mini' se gpt-5-nano não estiver disponível.
LLM_MODEL = "gpt-5-nano"

# Por que "postgresql+psycopg://" e não "postgresql+psycopg2://"?
# O SQLAlchemy usa o prefixo do connection string para selecionar o driver.
# "psycopg" seleciona o psycopg v3 (psycopg[binary]), exigido pelo
# langchain-postgres. O driver legado psycopg2 causaria falha silenciosa.
CONNECTION_STRING = (
    f"postgresql+psycopg://"
    f"{os.getenv('POSTGRES_USER')}:{os.getenv('POSTGRES_PASSWORD')}"
    f"@{os.getenv('POSTGRES_HOST', 'localhost')}:{os.getenv('POSTGRES_PORT', '5432')}"
    f"/{os.getenv('POSTGRES_DB')}"
)


# =============================================================================
# SEÇÃO 3 — CONECTAR AO VECTOR STORE EXISTENTE
# =============================================================================

# Por que GoogleGenerativeAIEmbeddings aqui também?
# O embedding da pergunta deve usar o MESMO modelo que embedding dos chunks.
# Modelos diferentes produzem espaços vetoriais distintos — incompatíveis.
# A pergunta vectorizada com outro modelo não encontrará seus vizinhos reais.
embeddings = GoogleGenerativeAIEmbeddings(model=EMBEDDING_MODEL)

# Por que PGVector(embeddings=...) e NÃO PGVector.from_documents()?
# from_documents() é o método de ESCRITA: ele apaga a coleção inteira
# (equivalente ao pre_delete_collection=True usado em ingest.py na Fase 2)
# e reinsereria documentos. Chamar from_documents() aqui destruiria todos
# os vetores armazenados sem aviso, deixando o banco vazio.
# O construtor PGVector(...) abre conexão de LEITURA — sem modificar nada.
vector_store = PGVector(
    embeddings=embeddings,
    collection_name=COLLECTION_NAME,
    connection=CONNECTION_STRING,
)


# =============================================================================
# SEÇÃO 4 — INSTANCIAR A LLM
# =============================================================================

# Por que temperature=0?
# Temperature controla o grau de "criatividade" (aleatoriedade) na geração.
# Em um sistema de Q&A fundamentado (RAG), criatividade é o oposto do que
# queremos: queremos respostas determinísticas, reproduzíveis e coladas ao
# contexto. Temperature > 0 aumenta o risco de alucinação — a LLM começa
# a "inventar" detalhes não presentes no CONTEXTO. Temperature=0 garante
# que a LLM produza sempre a mesma resposta para a mesma entrada.
#
# Por que dois provedores (Gemini + OpenAI)?
# Embedding é uma tarefa especializada de representação vetorial de texto —
# o gemini-embedding-001 é otimizado para isso e já estava em uso desde a
# Fase 2 (ingest.py). Trocar o modelo de embedding agora apagaria os vetores
# existentes. OpenAI (gpt-5-nano) é especificado no assignment para geração —
# instrução do avaliador. Cada provedor faz o que faz melhor.
llm = ChatOpenAI(model=LLM_MODEL, temperature=0)


# =============================================================================
# SEÇÃO 5 — REPL LOOP PRINCIPAL
# =============================================================================

print("Sistema de perguntas e respostas ativo. Pressione Ctrl+C ou Enter em branco para sair.\n")

try:
    while True:
        pergunta = input("PERGUNTA: ").strip()

        # Entrada vazia (só Enter) → sair graciosamente
        if not pergunta:
            print("Encerrando. Até logo!")
            break

        # -------------------------------------------------------------------
        # PASSO 1 — RECUPERAÇÃO (Retrieval)
        # Este é o R do RAG: recuperamos os k=10 chunks mais semanticamente
        # próximos da pergunta. O mesmo mecanismo de src/search.py — reutilizado
        # aqui sem alteração. O PGVector vectoriza a pergunta, consulta o índice
        # HNSW e retorna List[Tuple[Document, float]] com a distância coseno.
        # -------------------------------------------------------------------
        chunks = vector_store.similarity_search_with_score(pergunta, k=K)

        # -------------------------------------------------------------------
        # PASSO 2 — MONTAGEM DO CONTEXTO (Augmented)
        # Concatenamos o page_content dos chunks em um único bloco de texto.
        # Os scores (distâncias) são descartados: o bloco REGRAS do prompt
        # instrui a LLM a ignorar informações irrelevantes — não precisamos
        # de filtragem por score em Python. Separar por "\n\n" preserva a
        # legibilidade dos parágrafos para a LLM.
        # -------------------------------------------------------------------
        contexto = "\n\n".join([doc.page_content for doc, _ in chunks])

        # -------------------------------------------------------------------
        # PASSO 3 — CONSTRUÇÃO DO PROMPT
        # O grounding (fundamentação) é obtido inteiramente pelo bloco REGRAS,
        # NÃO por lógica Python. A LLM lê as regras e decide sozinha se a
        # resposta está no CONTEXTO ou não. Este é o ensinamento central do RAG:
        # o prompt é o mecanismo de controle — não o código ao redor.
        # O template abaixo é copiado verbatim de docs/instrucoes.md.
        # -------------------------------------------------------------------
        prompt = f"""CONTEXTO:
{contexto}

REGRAS:
- Responda somente com base no CONTEXTO.
- Se a informação não estiver explicitamente no CONTEXTO, responda:
  "Não tenho informações necessárias para responder sua pergunta."
- Nunca invente ou use conhecimento externo.
- Nunca produza opiniões ou interpretações além do que está escrito.

EXEMPLOS DE PERGUNTAS FORA DO CONTEXTO:
Pergunta: "Qual é a capital da França?"
Resposta: "Não tenho informações necessárias para responder sua pergunta."

Pergunta: "Quantos clientes temos em 2024?"
Resposta: "Não tenho informações necessárias para responder sua pergunta."

Pergunta: "Você acha isso bom ou ruim?"
Resposta: "Não tenho informações necessárias para responder sua pergunta."

PERGUNTA DO USUÁRIO:
{pergunta}

RESPONDA A "PERGUNTA DO USUÁRIO"
"""

        # -------------------------------------------------------------------
        # PASSO 4 — GERAÇÃO (Generation)
        # llm.invoke(prompt) envia o prompt para a API da OpenAI e retorna
        # um objeto AIMessage. A propriedade .content extrai o texto da resposta.
        # Usar str(resposta) retornaria a representação Python do objeto inteiro
        # — com metadados, tokens usados etc. — não apenas o texto gerado.
        # -------------------------------------------------------------------
        resposta = llm.invoke(prompt)
        print(f"RESPOSTA: {resposta.content}\n---\n")

except KeyboardInterrupt:
    print("\nEncerrando. Até logo!")
