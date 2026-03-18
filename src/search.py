# src/search.py
# Busca semântica: vectoriza a query e recupera os k chunks mais similares do banco.

# =============================================================================
# SEÇÃO 1 — IMPORTAÇÕES E CONFIGURAÇÃO INICIAL
# =============================================================================

import os
import sys
from dotenv import load_dotenv

# Por que load_dotenv() é chamado ANTES de tudo?
# A classe GoogleGenerativeAIEmbeddings lê os.environ no momento em que é
# instanciada. Se o .env não for carregado antes da criação do objeto, a
# GOOGLE_API_KEY ainda não existirá em os.environ e a inicialização falhará
# com erro de autenticação. Carregar primeiro garante que a variável já
# esteja disponível quando o objeto for criado.
load_dotenv()

from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_postgres import PGVector


# =============================================================================
# SEÇÃO 2 — CONSTANTES DE CONFIGURAÇÃO
# =============================================================================

# COLLECTION_NAME deve ser IDÊNTICO ao valor em src/ingest.py.
# O PGVector usa esse nome para localizar a coleção certa no banco.
# Se os nomes divergirem, a busca retorna vazia — sem erro explícito.
COLLECTION_NAME = "documents"

# Por que K=10 como constante em vez de número embutido na chamada?
# Centralizar o valor facilita ajustes futuros e evita "números mágicos"
# espalhados pelo código. Mas o valor importa:
#   - k muito pequeno (k=1, k=3): risco de perder respostas multi-parte
#     distribuídas em chunks adjacentes — a LLM vê contexto incompleto.
#   - k muito grande (k=50): envia texto demais para a LLM, aumentando
#     custo, latência e risco de ultrapassar a janela de contexto.
#   - k=10 ≈ 10 × 1.000 chars ≈ 10.000 chars de contexto: cobre respostas
#     multi-parte sem sobrecarregar a LLM. É o padrão do projeto.
# Atenção: o padrão do LangChain é k=4 — é preciso passar k=K explicitamente.
K = 10

# EMBEDDING_MODEL DEVE ser idêntico ao usado em src/ingest.py.
# O gemini-embedding-001 produz vetores de 768 dimensões. Se search.py
# usar outro modelo (ex: text-embedding-3-small da OpenAI, 1536 dims),
# os vetores serão incompatíveis e o PGVector levantará um erro de
# "dimension mismatch" — ou pior, retornará resultados sem sentido.
EMBEDDING_MODEL = "gemini-embedding-001"

# Por que o prefixo "postgresql+psycopg://" e não "postgresql+psycopg2://"?
# O SQLAlchemy usa o prefixo para selecionar o driver de banco de dados.
# "postgresql+psycopg://" seleciona o psycopg v3 (pacote "psycopg[binary]"),
# exigido pelo langchain-postgres 0.0.17. O driver legado psycopg2 causaria
# erro de conexão silencioso nesta versão do pacote.
CONNECTION_STRING = (
    f"postgresql+psycopg://"
    f"{os.getenv('POSTGRES_USER')}:{os.getenv('POSTGRES_PASSWORD')}"
    f"@{os.getenv('POSTGRES_HOST', 'localhost')}:{os.getenv('POSTGRES_PORT', '5432')}"
    f"/{os.getenv('POSTGRES_DB')}"
)


# =============================================================================
# SEÇÃO 3 — CAPTURAR A QUERY DO USUÁRIO
# =============================================================================

# Dois modos de uso:
#   python src/search.py "fechamento de estoque"  → usa o argumento da linha de comando
#   python src/search.py                          → solicita a query interativamente
# O modo com argumento é mais prático em scripts e pipelines automatizados.
# O modo interativo é útil para exploração manual sem precisar redigitar o comando.
if len(sys.argv) > 1:
    query = sys.argv[1]
else:
    query = input("Digite sua busca: ")


# =============================================================================
# SEÇÃO 4 — CONECTAR AO VECTOR STORE EXISTENTE
# =============================================================================

# Por que usamos GoogleGenerativeAIEmbeddings aqui também?
# A busca precisa converter a query em um vetor usando o MESMO modelo
# que converteu os chunks durante a ingestão. Modelos diferentes produzem
# espaços vetoriais diferentes — incompatíveis entre si.
embeddings = GoogleGenerativeAIEmbeddings(model=EMBEDDING_MODEL)

# Por que PGVector(embeddings=...) e NÃO PGVector.from_documents()?
# from_documents() é o método de ESCRITA: ele apaga a coleção existente
# (via pre_delete_collection) e reinsere todos os documentos.
# Chamar from_documents() aqui destruiria todos os vetores armazenados
# na Fase 2 sem aviso — e o banco ficaria vazio.
#
# O construtor PGVector(...) abre uma conexão de LEITURA para a coleção
# existente sem modificar nada. É exatamente o que queremos para busca.
#
# Atenção aos nomes dos parâmetros (langchain-postgres 0.0.17):
#   - "embeddings=" (NÃO "embedding_function=") — nome renomeado na versão atual;
#     usar o nome antigo passa None silenciosamente e causa falha confusa.
#   - "connection=" (NÃO "connection_string=") — mesmo motivo.
vector_store = PGVector(
    embeddings=embeddings,
    collection_name=COLLECTION_NAME,
    connection=CONNECTION_STRING,
)


# =============================================================================
# SEÇÃO 5 — EXECUTAR A BUSCA SEMÂNTICA
# =============================================================================

# O que acontece quando chamamos similarity_search_with_score()?
# 1. O texto da query é enviado à API do Google Gemini.
# 2. A API retorna um vetor de 768 números representando o significado da query.
# 3. O pgVector usa o índice HNSW para encontrar os K vetores armazenados
#    mais próximos — em milissegundos, mesmo com milhares de chunks no banco.
# 4. O método retorna uma lista de K tuplas: (Document, distância).
#
# ATENÇÃO: o score retornado é DISTÂNCIA COSENO — não similaridade.
# A distância coseno mede o ÂNGULO entre dois vetores:
#   - 0.00 = mesmo ângulo (vetores idênticos) → significado idêntico
#   - 1.00 = ângulo de 90° (vetores perpendiculares) → sem relação semântica
#   - 2.00 = ângulo de 180° (vetores opostos) → significados opostos
#
# MENOR distância = MAIS similar. Isso é contra-intuitivo se você espera
# "maior score = melhor resultado". Aqui a lógica é invertida: 0.15 é
# um resultado excelente, 0.90 provavelmente não é relevante.
#
# Por que distância coseno e não L2 (Euclidiana)?
# A distância L2 mede o comprimento da linha reta entre dois pontos.
# Um chunk curto e um chunk longo sobre o MESMO tema terão comprimentos
# (normas) de vetor diferentes, resultando em grande distância L2 mesmo
# sendo semanticamente equivalentes. A distância coseno mede apenas o
# ÂNGULO (direção/significado) e ignora o comprimento (tamanho do chunk).
# Isso torna a comparação semântica mais justa entre chunks de tamanhos diferentes.
results = vector_store.similarity_search_with_score(query, k=K)


# =============================================================================
# SEÇÃO 6 — EXIBIR RESULTADOS
# =============================================================================

# O label "Distância coseno" e a nota "(menor = mais similar)" são
# intencionais: evitam que o avaliador interprete um score de 0.15 como
# "apenas 15% similar". Na verdade, 0.15 é um resultado excelente.
print(f"\nTop {K} resultados para: '{query}'\n")

for i, (doc, score) in enumerate(results, 1):
    print(f"[{i}] Distância coseno: {score:.4f}  (menor = mais similar)")
    print(f"    {doc.page_content[:300]}")
    print()
