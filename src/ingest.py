# src/ingest.py
# Pipeline completo de ingestão de PDF: carrega → divide → gera embeddings → armazena vetores.

# =============================================================================
# SEÇÃO 1 — IMPORTAÇÕES E CONFIGURAÇÃO INICIAL
# =============================================================================

import os
import time
from dotenv import load_dotenv

# Por que load_dotenv() é chamado ANTES de tudo?
# A classe GoogleGenerativeAIEmbeddings lê os.environ no momento em que é instanciada.
# Se o .env não for carregado antes da criação do objeto, a GOOGLE_API_KEY
# ainda não existirá em os.environ e a inicialização falhará com erro de
# autenticação. Carregar primeiro garante que a variável já esteja disponível.
load_dotenv()

from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_postgres import PGVector


# =============================================================================
# SEÇÃO 2 — CONSTANTES DE CONFIGURAÇÃO
# =============================================================================
# Por que centralizar as constantes aqui?
# Deixar os parâmetros no topo facilita ajustes futuros sem precisar
# caçar valores espalhados pelo código. Um único ponto de modificação
# reduz o risco de inconsistências entre chamadas diferentes.

PDF_PATH = "document.pdf"
COLLECTION_NAME = "documents"
CHUNK_SIZE = 1000
CHUNK_OVERLAP = 150
EMBEDDING_MODEL = "gemini-embedding-001"

# Por que enviar em batches pequenos com pausa?
# A API gratuita do Google Gemini tem limite de requisições por minuto.
# Enviar todos os chunks de uma vez (67 chunks) dispara o erro 429 RESOURCE_EXHAUSTED.
# Com BATCH_SIZE=5, enviamos 5 chunks por vez e aguardamos BATCH_DELAY segundos
# antes do próximo grupo — mantendo o ritmo dentro do limite gratuito.
BATCH_SIZE = 5
BATCH_DELAY = 10  # segundos de pausa entre batches

# Por que o prefixo "postgresql+psycopg://" e não "postgresql://" ou "postgresql+psycopg2://"?
# O SQLAlchemy usa o prefixo para escolher o driver de banco de dados.
# "postgresql+psycopg://" seleciona o psycopg v3 (pacote "psycopg[binary]"),
# que é o driver exigido pelo langchain-postgres 0.0.17.
# "postgresql+psycopg2://" selecionaria o driver legado psycopg2, incompatível
# com esta versão do langchain-postgres e causaria erro de conexão silencioso.
CONNECTION_STRING = (
    f"postgresql+psycopg://"
    f"{os.getenv('POSTGRES_USER')}:{os.getenv('POSTGRES_PASSWORD')}"
    f"@{os.getenv('POSTGRES_HOST', 'localhost')}:{os.getenv('POSTGRES_PORT', '5432')}"
    f"/{os.getenv('POSTGRES_DB')}"
)


# =============================================================================
# SEÇÃO 3 — PASSO 1: CARREGAR O PDF
# =============================================================================

# Por que usar PyPDFLoader em vez de abrir o arquivo diretamente?
# O PyPDFLoader converte cada página do PDF em um objeto Document — o
# "contêiner padronizado" do LangChain. Cada Document tem dois campos:
#   - page_content: o texto extraído da página
#   - metadata: informações como source (caminho do arquivo) e page (número da página)
# Ao usar Document, todas as etapas seguintes do pipeline (splitter, PGVector)
# falam a mesma "língua", independentemente do formato original do arquivo.
# É como usar um contêiner de carga padronizado: qualquer navio (pipeline) aceita,
# sem precisar saber se dentro há eletrônicos ou roupas (PDF, DOCX, HTML...).
loader = PyPDFLoader(PDF_PATH)
documents = loader.load()
print(f"[1/3] Carregado: {len(documents)} páginas de '{PDF_PATH}'")


# =============================================================================
# SEÇÃO 4 — PASSO 2: DIVIDIR EM CHUNKS
# =============================================================================

# Por que RecursiveCharacterTextSplitter e não CharacterTextSplitter?
# O CharacterTextSplitter corta no exato caractere 1000, podendo partir
# palavras ou frases no meio — perde contexto na fronteira.
# O RecursiveCharacterTextSplitter tenta separadores em ordem de preferência:
#   ["\n\n", "\n", " ", ""]
# ou seja: tenta primeiro dividir por parágrafo, depois por linha, depois por
# palavra, e só como último recurso corta no meio de uma palavra.
# Isso preserva unidades de significado e produz chunks mais coerentes.
#
# Por que chunk_size=1000 e chunk_overlap=150?
# 1000 caracteres ≈ um parágrafo — específico o suficiente para ser útil
# em busca semântica sem perder o contexto local.
# 150 caracteres de overlap ≈ uma frase — garante que informações na
# fronteira entre dois chunks apareçam em ambos, evitando respostas truncadas.
#
# Por que add_start_index=True?
# Armazena no metadata o offset de caracteres de cada chunk dentro do documento
# original. Isso facilita depuração ("este chunk começa no caractere 3.450")
# e futuramente pode ser usado para atribuição de fonte com número de parágrafo.
splitter = RecursiveCharacterTextSplitter(
    chunk_size=CHUNK_SIZE,
    chunk_overlap=CHUNK_OVERLAP,
    add_start_index=True,
)
chunks = splitter.split_documents(documents)
print(f"[2/3] Dividido: {len(documents)} páginas → {len(chunks)} chunks")


# =============================================================================
# SEÇÃO 5 — PASSO 3 E 4: GERAR EMBEDDINGS E ARMAZENAR VETORES
# =============================================================================

# Por que gerar embeddings?
# Um embedding converte texto em um vetor de 768 números (para o modelo
# gemini-embedding-001). Textos com significados parecidos produzem vetores
# com valores parecidos — é como coordenadas GPS para o significado:
# dois bairros próximos têm lat/lon parecidos; duas frases parecidas têm
# vetores parecidos. Isso permite busca por similaridade semântica, não apenas
# por palavras-chave iguais.
embeddings = GoogleGenerativeAIEmbeddings(model=EMBEDDING_MODEL)

# Por que criar o PGVector separado do add_documents()?
# Antes usávamos PGVector.from_documents() que enviava todos os chunks de uma vez.
# Agora separamos em dois passos para poder controlar o ritmo de envio:
#   1. PGVector(...) — cria/limpa a coleção no banco (pre_delete_collection=True)
#      sem enviar nenhum embedding ainda.
#   2. add_documents(batch) em loop — envia BATCH_SIZE chunks por vez com pausa
#      entre os grupos, respeitando o limite da API gratuita do Google Gemini.
#
# Por que pre_delete_collection=True?
# Sem isso, toda execução do script ACRESCENTA novos registros ao banco.
# Na segunda execução teríamos 20 chunks, na terceira 30, etc. A busca
# retornaria o mesmo chunk várias vezes, enviando contexto duplicado para a LLM.
# Com pre_delete_collection=True, o banco é limpo antes de reinserir —
# o script se torna idempotente (sempre produz o mesmo resultado).
#
# Por que o parâmetro se chama "embedding=" e não "embedding_function="?
# Por que o parâmetro se chama "connection=" e não "connection_string="?
# O langchain-postgres 0.0.17 renomeou esses parâmetros em relação à versão
# legada. Usar o nome antigo não gera erro explícito — passa None silenciosamente
# e causa uma falha confusa de conexão ou autenticação. Usar os nomes corretos
# é obrigatório para esta versão do pacote.
vector_store = PGVector(
    embeddings=embeddings,
    connection=CONNECTION_STRING,
    collection_name=COLLECTION_NAME,
    pre_delete_collection=True,
)

total_batches = (len(chunks) + BATCH_SIZE - 1) // BATCH_SIZE
for i in range(0, len(chunks), BATCH_SIZE):
    batch = chunks[i : i + BATCH_SIZE]
    batch_num = i // BATCH_SIZE + 1
    vector_store.add_documents(batch)
    print(f"[3/3] Batch {batch_num}/{total_batches} armazenado ({len(batch)} chunks)...")
    if i + BATCH_SIZE < len(chunks):
        time.sleep(BATCH_DELAY)

print(f"[3/3] Armazenado: {len(chunks)} vetores na coleção '{COLLECTION_NAME}'")
print("Ingestão concluída.")

# Para verificar no banco de dados após a ingestão:
# docker exec pgvector_db psql -U user -d vectordb -c "SELECT COUNT(*) FROM langchain_pg_embedding;"
# Deve retornar: 10 linhas (para o PDF "document.pdf" com 5 páginas)
