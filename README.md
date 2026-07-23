# Sistema de Busca Semântica com RAG — MBA IA

Sistema CLI que responde perguntas com base exclusivamente no conteúdo de um arquivo PDF,
utilizando LangChain, PostgreSQL + pgVector e modelos Gemini (Google AI).

---

## Pré-requisitos

- Python 3.10 ou superior
- Docker Desktop instalado e **em execução**
- Conta no [Google AI Studio](https://aistudio.google.com/apikey) com uma `GOOGLE_API_KEY` gratuita

---

## Configuração

**1. Clone e entre no repositório**

```bash
git clone <url-do-repositório>
cd <nome-do-repositório>
```

**2. Crie e ative o ambiente virtual**

```bash
python -m venv venv
```

```bash
# Linux/Mac:
source venv/bin/activate

# Windows (PowerShell):
venv\Scripts\activate
```

**3. Instale as dependências**

```bash
pip install -r requirements.txt
```

**4. Configure as variáveis de ambiente**

```bash
cp .env.example .env
# Abra o arquivo .env e preencha: GOOGLE_API_KEY=sua_chave_aqui
# As variáveis POSTGRES_* já têm valores padrão — não é necessário alterar.
```

**5. Arquivo PDF**

```bash
# O arquivo document.pdf já está incluído na raiz do repositório — nenhuma ação necessária.
# Para usar outro PDF, substitua document.pdf na raiz (mesmo nome de arquivo).
# Atenção: arquivos PDF devem ter camada de texto (PDFs escaneados sem OCR não funcionam).
```

---

## Executando o projeto

**1. Inicie o banco de dados**

```bash
docker compose up -d
```

**2. Execute a ingestão do PDF**

> Execute APENAS após o banco estar rodando (passo 1).

```bash
python src/ingest.py
```

Saída esperada:

```
[1/3] Carregado: X páginas de 'document.pdf'
[2/3] Dividido: X páginas → Y chunks
[3/3] Armazenado: Y vetores na coleção 'documents'
Ingestão concluída.
```

**3. Inicie o chat**

```bash
python src/chat.py
```

---

## Exemplo de uso

```
PERGUNTA: Qual o faturamento da Empresa SuperTechIABrazil?
RESPOSTA: O faturamento foi de 10 milhões de reais.

---

PERGUNTA: Quantos clientes temos em 2024?
RESPOSTA: Não tenho informações necessárias para responder sua pergunta.
```

Para encerrar o chat, pressione `Ctrl+C` ou `Enter` sem digitar nada.

---

## Busca diagnóstica (opcional)

```bash
python src/search.py "sua pergunta aqui"
```

Exibe os 10 chunks mais relevantes do banco com suas pontuações de similaridade coseno. Útil para verificar se a ingestão funcionou corretamente.

---

## Como funciona (pipeline RAG)

1. **Ingestão** — O PDF é lido, dividido em chunks de 1000 caracteres (overlap 150) e cada chunk é convertido em um vetor de 768 números (embedding) pelo modelo `gemini-embedding-001`. Os vetores são armazenados no PostgreSQL com pgVector.
2. **Pergunta** — Ao receber uma pergunta, o chat a converte em um vetor usando o mesmo modelo de embedding.
3. **Busca** — O vetor da pergunta é comparado com os vetores armazenados. Os 10 chunks mais similares (k=10) são recuperados por distância coseno.
4. **Geração** — Os 10 chunks são injetados em um prompt junto com a pergunta. O modelo `gemini-2.5-flash-lite` responde usando APENAS o conteúdo dos chunks.
5. **Grounding** — Se a resposta não estiver nos chunks, o modelo retorna a frase padrão de fallback, evitando alucinações.

---

## Estrutura do projeto

```
├── docker-compose.yml          # PostgreSQL + pgVector via Docker
├── requirements.txt            # Dependências Python
├── .env.example                # Template de variáveis de ambiente
├── src/
│   ├── ingest.py               # Ingestão: PDF → chunks → embeddings → pgVector
│   ├── search.py               # Busca diagnóstica: query → top-10 chunks
│   └── chat.py                 # Chat CLI: REPL com RAG
├── document.pdf                # PDF já incluído para ingestão
├── docker/
│   └── init.sql                # Cria a extensão vector no Postgres na primeira subida
├── docs/
│   ├── instrucoes.md                # Enunciado original do desafio
│   ├── LEARNING-infrastructure.md   # Docker, pgVector, psycopg — conceitos
│   ├── LEARNING-ingestion.md        # Loaders, chunking, embeddings — conceitos
│   └── LEARNING-rag.md             # RAG, prompt engineering, alucinação — conceitos
└── README.md
```

---

## Documentação de aprendizado

Os arquivos em `docs/LEARNING-*.md` explicam cada componente com analogias para iniciantes:

- [LEARNING-infrastructure.md](docs/LEARNING-infrastructure.md) — Por que Docker? Por que pgVector? O que é psycopg?
- [LEARNING-ingestion.md](docs/LEARNING-ingestion.md) — O que é um Document? Por que RecursiveCharacterTextSplitter? O que são embeddings?
- [LEARNING-rag.md](docs/LEARNING-rag.md) — O que é RAG? Por que k=10? Como evitar alucinações? RAG vs Fine-tuning.

---

## Resetando o banco de dados

Para reiniciar do zero (apaga todos os vetores e recria o banco):

```bash
docker compose down -v
docker compose up -d
python src/ingest.py
```

Re-executar `ingest.py` sem fazer o reset é seguro — o script limpa a coleção antes de reinserir.

---

## Solução de problemas

| Erro | Causa | Solução |
|------|-------|---------|
| `Cannot connect to the Docker daemon` | Docker Desktop não está em execução | Abra o Docker Desktop e aguarde iniciar |
| `Connection refused` ao rodar `ingest.py` ou `chat.py` | Banco não iniciado | Execute `docker compose up -d` antes dos scripts Python |
| `FileNotFoundError: document.pdf` | PDF não colocado no caminho correto | Copie o PDF para `document.pdf` |
| Porta 5432 em conflito | PostgreSQL local já usa a porta | Pare o PostgreSQL local: `sudo systemctl stop postgresql` (Linux) ou via Services (Windows) |
| `ModuleNotFoundError` | Dependências não instaladas ou venv não ativado | Ative o venv e rode `pip install -r requirements.txt` |
