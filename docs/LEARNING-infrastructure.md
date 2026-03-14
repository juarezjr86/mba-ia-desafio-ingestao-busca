# Aprendizado: Infraestrutura — Docker, pgVector e Gerenciamento de Segredos

> Este documento explica o **porquê** de cada decisão de infraestrutura do projeto.
> O código já mostra *o que* fazer. Este documento mostra *por que* fazemos dessa forma.

---

## 1. Por que Docker?

### O problema que o Docker resolve

Imagine que você pede para um colega executar seu projeto. Você passa as instruções:
"Instale o PostgreSQL 16, habilite a extensão pgVector, configure o usuário, a senha e o banco."

Seu colega usa Windows. Você usa Mac. As instruções são completamente diferentes. E mesmo que
o sistema operacional fosse o mesmo, a versão do PostgreSQL instalada pode variar. Resultado:
"funciona na minha máquina" — o pesadelo do desenvolvimento de software.

**O Docker resolve isso empacotando tudo em um "container"** — pense em um container como um
computador virtual muito leve que roda dentro do seu computador. Dentro desse container, o
ambiente é sempre idêntico: mesmo sistema operacional, mesma versão do PostgreSQL, mesma
configuração — independente de onde o container seja executado.

### A analogia do container de navio

O Docker se chama Docker porque se inspira no container de transporte marítimo. Antes dos
containers padronizados, cada carga precisava ser desembarcada e reembalada de formas diferentes
para cada navio. Com containers padronizados, você empacota a carga uma vez e ela pode ser
transferida para qualquer navio, trem ou caminhão sem reembalagem.

No software: você empacota o banco de dados uma vez (em uma imagem Docker) e ele roda
em qualquer máquina que tenha Docker instalado, sem configuração adicional.

### O que é docker-compose.yml?

Se o Docker gerencia um container, o `docker-compose.yml` gerencia um *conjunto* de containers.
Neste projeto, temos apenas um (o banco de dados), mas em aplicações reais você poderia ter
banco de dados + aplicação + servidor de cache, todos definidos no mesmo arquivo e iniciados
com um único comando.

O arquivo `docker-compose.yml` é como a receita do ambiente: ele descreve qual imagem usar,
quais portas expor, quais variáveis de ambiente configurar e quais volumes montar.

```yaml
# Exemplo simplificado do nosso docker-compose.yml
image: pgvector/pgvector:pg16   # Qual "software" rodar
ports:
  - "5432:5432"                  # Porta do container -> porta da sua máquina
volumes:
  - pgdata:/var/lib/postgresql/data  # Onde os dados persistem
```

### Por que a imagem `pgvector/pgvector:pg16` e não outra?

Existem duas imagens que aparecem em tutoriais antigos:
- `ankane/pgvector` — imagem da comunidade, **não é mais mantida**
- `pgvector/pgvector:pg16` — imagem **oficial**, mantida pelo projeto pgVector

Sempre usar a imagem oficial garante atualizações de segurança e compatibilidade com as
versões mais recentes da extensão. A tag `:pg16` fixa na versão 16 do PostgreSQL — sem ela,
`:latest` pode mudar para PostgreSQL 17 e quebrar dependências.

---

## 2. O que é pgVector e por que é uma extensão?

### PostgreSQL como plataforma extensível

O PostgreSQL não é apenas um banco de dados — é uma **plataforma extensível**. Ele foi
projetado para que desenvolvedores possam adicionar novos tipos de dados, novos operadores e
novas funções sem modificar o código do PostgreSQL em si.

Pense no PostgreSQL como um smartphone. O sistema operacional do smartphone já vem com
recursos básicos (ligar, tirar foto, enviar mensagem). Mas você instala *aplicativos* para
adicionar funcionalidades específicas: um app de tradução, um app de mapas especializados.
As extensões do PostgreSQL são esses "aplicativos" — elas adicionam capacidades sem substituir
o banco de dados inteiro.

### O que pgVector adiciona?

O pgVector adiciona três coisas ao PostgreSQL:

1. **Tipo de dado `vector`** — um novo tipo de coluna para armazenar arrays de números de ponto
   flutuante (os vetores de embedding). Sem pgVector, você não pode declarar
   `embedding vector(1536)` em uma tabela.

2. **Operadores de distância** — funções para calcular "quão parecidos" são dois vetores:
   - `<=>` distância cosseno (usada neste projeto — correta para embeddings normalizados)
   - `<->` distância euclidiana
   - `<#>` produto interno

3. **Índices de busca aproximada (ANN)** — o índice HNSW que o `langchain-postgres` cria
   automaticamente. Sem esse índice, buscar os 10 vetores mais próximos entre milhares
   exigiria comparar o vetor da pergunta com CADA vetor armazenado — lento demais.
   O índice HNSW é como um índice de um livro: em vez de ler o livro inteiro para encontrar
   uma palavra, você consulta o índice e vai direto à página certa.

### Por que CREATE EXTENSION é necessário?

A imagem `pgvector/pgvector:pg16` já vem com o código da extensão compilado e instalado
no servidor. Mas o PostgreSQL não a ativa automaticamente — isso é intencional, para que
extensões não consumam memória ou espaço em bancos que não precisam delas.

O comando `CREATE EXTENSION IF NOT EXISTS vector;` no `docker/init.sql` **ativa** a extensão
para o nosso banco de dados `vectordb`. Após isso, o tipo `vector`, os operadores e os índices
HNSW ficam disponíveis.

### Por que init.sql em vez de Python?

O arquivo `docker/init.sql` é montado em `/docker-entrypoint-initdb.d/` — um diretório
especial que o PostgreSQL do Docker executa automaticamente no **primeiro** start do container
(quando o volume de dados está vazio). Isso garante que a extensão existe **antes** de qualquer
código Python tentar criar tabelas.

Se deixássemos para o Python criar a extensão, precisaríamos de tratamento de erro especial
no código e dependência da ordem de execução. O init.sql é declarativo e automático.

**Atenção:** O init.sql só roda em uma **inicialização limpa** (volume vazio). Se você já
rodou `docker compose up` antes de adicionar o init.sql, precisa destruir o volume com
`docker compose down -v` para forçar a re-inicialização.

---

## 3. psycopg v3 vs psycopg2 — por que importa?

### A confusão mais comum neste projeto

`psycopg` (v3) e `psycopg2` são dois pacotes Python diferentes para conectar ao PostgreSQL.
O nome parecido causa confusão frequente. Este projeto usa **obrigatoriamente o v3**.

| | psycopg2 | psycopg (v3) |
|---|---|---|
| Pacote | `psycopg2-binary` | `psycopg[binary]` |
| Prefixo de conexão | `postgresql+psycopg2://` | `postgresql+psycopg://` |
| Compatível com `langchain-postgres` | Nao | Sim |
| Status | Legado (ainda funciona em outros contextos) | Atual, requerido aqui |

### Por que langchain-postgres exige v3?

O pacote `langchain-postgres` foi escrito usando a API do psycopg v3, que tem uma interface
assíncrona mais moderna. Instalar `psycopg2-binary` **não** satisfaz essa dependência —
o Python consegue importar, mas a conexão falha em runtime com um erro de driver.

O sinal no string de conexão:
- `postgresql+psycopg://` — psycopg v3 (correto)
- `postgresql+psycopg2://` — psycopg v2 (incorreto para este projeto)

Neste projeto, o string de conexão começa sempre com `postgresql+psycopg://`.

### Por que `psycopg[binary]` e não apenas `psycopg`?

O pacote `psycopg` (sem sufixo) compila código C durante a instalação — isso requer um
compilador C instalado na máquina (`gcc`, `clang`, Xcode command line tools, etc.).
O sufixo `[binary]` instrui o pip a baixar uma versão pré-compilada, sem necessidade de
compilador. Para um ambiente de aprendizado e desenvolvimento, `[binary]` é a escolha certa.

---

## 4. Por que variáveis de ambiente protegem sua chave da OpenAI?

### O risco de hardcoding

Imagine que você escreve o seguinte no código Python:

```python
# NUNCA faca isso!
openai.api_key = "sk-proj-abc123def456..."
```

E faz o commit desse arquivo no GitHub. Em menos de 1 hora, bots automatizados que monitoram
o GitHub encontram sua chave. Eles a usam para gerar texto, criar imagens ou treinar modelos —
tudo na sua conta. Desenvolvedores já receberam cobranças de milhares de dólares por deixar
chaves expostas em repositórios públicos.

### O padrao .env + python-dotenv

O padrão correto separa **configuração** (qual modelo usar, qual banco conectar) do
**segredo** (a senha real, a chave da API):

1. **`.env.example`** (commitado, sem segredos) — mostra quais variáveis são necessárias
2. **`.env`** (nunca commitado, com segredos reais) — contém os valores reais
3. **`.gitignore`** — lista `.env` para que o git nunca o rastreie
4. **`python-dotenv`** — lê o `.env` em runtime e injeta as variáveis no processo Python

```python
# Em qualquer script src/*.py
from dotenv import load_dotenv
import os

load_dotenv()  # Le .env e injeta no os.environ

api_key = os.getenv("OPENAI_API_KEY")  # Le da variavel de ambiente, nao do codigo
```

Dessa forma, o código em si não contém segredos — apenas referências a variáveis de ambiente.
O arquivo `.env` fica apenas na sua máquina local.

---

## 5. Armadilhas comuns e como evitá-las

### Armadilha 1: psycopg2 instalado em vez de psycopg (v3)

**O que acontece:** `pip install psycopg2-binary` funciona sem erros, mas ao executar
`ingest.py`, aparece um erro como "connection string not supported" ou "could not load backend".

**Como identificar:** O string de conexão usa `postgresql+psycopg://` mas o pacote instalado
é `psycopg2`. Execute `pip show psycopg` — se retornar "not found", o driver errado foi instalado.

**Solução:** `pip uninstall psycopg2-binary && pip install psycopg[binary]`

### Armadilha 2: venv não ativado

**O que acontece:** `pip install -r requirements.txt` funciona, mas `python src/ingest.py`
retorna `ModuleNotFoundError: No module named 'langchain'`.

**Por que:** O pip instalou os pacotes no Python do sistema, não no venv. Quando você executa
`python`, está usando o Python do sistema (sem os pacotes).

**Como identificar:** Verifique se o prompt do terminal tem o prefixo `(venv)`.
Execute `which python` (Mac/Linux) ou `where python` (Windows) — deve apontar para
`venv/bin/python` ou `venv\Scripts\python`.

**Solução:** Ative o venv: `source venv/bin/activate` (Mac/Linux) ou `venv\Scripts\activate` (Windows).

### Armadilha 3: init.sql não re-executado após adição tardia

**O que acontece:** Você cria `docker/init.sql` depois de já ter rodado `docker compose up`.
Ao tentar usar o banco, aparece "ERROR: type vector does not exist".

**Por que:** O PostgreSQL do Docker só executa `/docker-entrypoint-initdb.d/` scripts em uma
inicialização limpa (volume vazio). Se o volume `pgdata` já tem dados, os scripts são ignorados.

**Solução:** Destrua o volume e reinicie: `docker compose down -v && docker compose up -d`
O `-v` remove o volume de dados. O banco é recriado do zero, e o init.sql roda desta vez.

### Armadilha 4: Porta 5432 já em uso

**O que acontece:** `docker compose up` falha com "bind: address already in use (0.0.0.0:5432)".

**Por que:** Uma instalação local do PostgreSQL (ou outro serviço) já ocupa a porta 5432.

**Solucoes:**
- Opção A: Pare o PostgreSQL local antes de subir o Docker.
- Opção B: Altere o mapeamento de portas no `docker-compose.yml` para `"5433:5432"` e
  atualize `POSTGRES_PORT=5433` no `.env`.

---

## 6. Resumo das decisões de infraestrutura

| Decisão | Alternativa Descartada | Motivo |
|---|---|---|
| `pgvector/pgvector:pg16` | `ankane/pgvector` | Imagem oficial e mantida; tag `:pg16` evita mudanças inesperadas |
| `psycopg[binary]` (v3) | `psycopg2-binary` | `langchain-postgres` requer v3; v2 falha em runtime |
| `langchain-postgres.PGVector` | `langchain_community.vectorstores.PGVector` | A versão do community está depreciada no LangChain v0.3+ |
| `pip freeze > requirements.txt` | Versões manuais | Captura exatamente o que o resolver do pip escolheu; reprodutível |
| `docker/init.sql` | CREATE EXTENSION no Python | Garante que a extensão existe antes de qualquer código Python conectar |
| `.env` + python-dotenv | Chave hardcoded | Segurança; chaves hardcoded no código são um vetor de vazamento frequente |

---

*Documento criado na Fase 1 — Infraestrutura.*
*Última atualização: Fase 1, Plano 02.*
*Referências: `docker-compose.yml`, `requirements.txt`, `docker/init.sql`, `.env.example`*
