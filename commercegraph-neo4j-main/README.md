# CommerceGraph — E-commerce Intelligence with Neo4j

> Este projeto é um exercício de modelagem de dados de e-commerce em Neo4j. Criei um gerador de dados fictícios em Python para testar relações entre clientes, pedidos, produtos e fornecedores sem usar informações reais. Quero usar o projeto para praticar consultas Cypher e comparar perguntas que dependem de percorrer essas relações.
> **Status:** Fase 1 — Base de projeto e conjuntos de dados.

## 1. Problema de negócio

> Os dados de um e-commerce possuem várias entidades conectadas entre si. Clientes fazem pedidos, pedidos possuem produtos, produtos estão ligados a categorias e marcas, fornecedores abastecem esses produtos, e cada pedido também tem suas informações de pagamento e entrega.

A ideia do CommerceGraph é representar todas essas relações no Neo4j, permitindo explorar as conexões entre os dados e realizar consultas de múltiplos saltos (multi-hop) de forma mais intuitiva utilizando Cypher.

## 2. Por que plataforma de banco de dados de grafos?

> O modelo de grafos se destaca quando precisamos analisar as relações entre os dados, como identificar produtos que costumam ser comprados juntos, entender as dependências entre fornecedores ou descobrir conexões entre clientes e produtos.

A proposta deste projeto é justamente explorar esses cenários em que o banco de grafos faz diferença, mostrando suas vantagens sem desconsiderar a importância dos bancos relacionais.

## 3. Technology

- Neo4j Aura (managed graph database)
- Cypher
- Python 3.10+
- Neo4j Python Driver
- CSV for portable source data

## 4. Modelo de grafo

### Node labels

`Customer`, `Order`, `Product`, `Category`, `Brand`, `Supplier`, `Payment`, `Shipment`, `Review`

### Relacionamentos

| Relationship   | Pattern            | Meaning                       |
| -------------- | ------------------ | ----------------------------- |
| `PLACED`       | Customer → Order   | Customer placed an order      |
| `CONTAINS`     | Order → Product    | Order contains a product      |
| `IN_CATEGORY`  | Product → Category | Product belongs to a category |
| `BELONGS_TO`   | Product → Brand    | Product belongs to a brand    |
| `SUPPLIES`     | Supplier → Product | Supplier supplies a product   |
| `HAS_PAYMENT`  | Order → Payment    | Order has a payment           |
| `HAS_SHIPMENT` | Order → Shipment   | Order has a shipment          |
| `WROTE`        | Customer → Review  | Customer wrote a review       |
| `REVIEWS`      | Review → Product   | Review refers to a product    |

### Sobre a modelagem

- Cada node (nó) possui um identificador ne negócio (id).
- Os relacionamentos são criados pelo 'MERGE' para tomar as importações reptíveis.
- Um pedido contém varios produtos e um produto pode conter diversos pedidos.
- Os dados são fictícios, ou seja, nunca deve interpreta-los como informações de clientes/dados comerciais reais.

## 5. Estrutura Repository

```text
commercegraph-neo4j/
├── data/                  # Generated CSV files
├── cypher/                # Constraints, schema, validation and queries
├── docs/                  # Architecture, model, discovery and troubleshooting
├── scripts/               # Dataset generation and Aura import
├── src/commercegraph/     # Reusable database, analytics, visualization and dashboard components
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## 6. Quick start

### Requirements

- Python 3.10 ou última versão (mais recente)
- Neo4j Aura database e conexão URI
- Acesso a instância Aura

### Instalação de dependencias

```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate

pip install -r requirements.txt
```

### Dataset fictício

```bash
python scripts/generate_dataset.py
```

### Configuração de credenciais (env)

Copie `.env.example` para `.env` e preencha os detalhes de conexão para Neo4j Aura:

```env
NEO4J_URI=neo4j+s://<your-aura-id>.databases.neo4j.io
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=your_password
NEO4J_DATABASE=neo4j
```

Nunca commit .env ou credenciais do database.

### Teste de conexão (somente leitura)

Com `.env` preenchido, execute:

```bash
python scripts/test_connection.py
```

O teste verifica a conectividade e consulta a contagem de nós sem alterar o
banco. O driver é fechado mesmo se a verificação ou a consulta falhar.

### Fingerprint dos pares de produtos entregues (somente leitura)

Com `.env` configurado, gere o fingerprint SHA-256 dos pares distintos de
pedido e produto associados a pedidos `delivered`:

```bash
python scripts/generate_dataset_fingerprint.py
```

O script consulta somente `order_id` e `product_id`, delega a canonicalização e
o cálculo à implementação existente e imprime o hash. Não grava no Neo4j nem
cria arquivos locais.

### Executar uma consulta de analytics (somente leitura)

```bash
python scripts/run_analytics.py
```

O exemplo carrega consultas Cypher existentes para inventariar nós por label,
contar o total exato de nós e inventariar relacionamentos. Exporta os resultados
para `data/analytics/database_inventory.csv`,
`data/analytics/database_total_nodes.csv` e
`data/analytics/relationship_inventory.csv`. As consultas são carregadas de
arquivos `.cypher`, sem duplicá-las no código Python. Por padrão, saídas
existentes não são sobrescritas; use
`python scripts/run_analytics.py --overwrite` para substituí-las explicitamente.

### Gerar gráfico do inventário

```bash
python scripts/generate_charts.py
```

O script lê `data/analytics/database_inventory.csv` e grava um gráfico de
barras Plotly autocontido em `reports/figures/node_inventory.html`. Não acessa
o Neo4j.

### Dashboard Streamlit

```bash
streamlit run src/commercegraph/dashboard/app.py
```

O dashboard lê os CSVs em `data/analytics/` sem se conectar ao Neo4j. Para
atualizar os indicadores, execute `python scripts/run_analytics.py --overwrite`
com a conexão configurada. Quando um CSV não estiver disponível, o indicador
correspondente é exibido como indisponível em vez de ser estimado.

### Customer analytics

Com `.env` configurado, extraia os resultados das consultas existentes de
comportamento e segmentação dos clientes:

```bash
python scripts/run_customer_analytics.py
```

O script cria `data/analytics/customer_purchase_behavior.csv` e
`data/analytics/customer_segmentation.csv`. Para substituir resultados já
existentes, execute com `--overwrite`. A página Customer Analytics do dashboard
consome esses CSVs; ela não consulta o Neo4j. O valor bruto considera todos os
pedidos, enquanto valor entregue e ticket médio consideram apenas pedidos com
status `delivered`.

### Supplier analytics

Com `.env` configurado, execute as consultas existentes de cobertura,
dependência de produtos, concentração e HHI:

```bash
python scripts/run_supplier_analytics.py
```

O script exporta os resultados para `data/analytics/`; saídas existentes não
são sobrescritas por padrão. Use `--overwrite` para atualizá-las. A página
Supplier Analytics consome apenas esses CSVs e apresenta cobertura, dependência
e concentração dos fornecedores sem conexão direta ao Neo4j.

### Product analytics

Com `.env` configurado, execute a consulta existente de desempenho de produtos:

```bash
python scripts/run_product_analytics.py
```

O script exporta `data/analytics/product_performance.csv`; use `--overwrite`
para atualizar um resultado existente. A página Product Analytics consome esse
CSV e distingue o preço cadastrado em `Product.price` do preço efetivo em
`CONTAINS.unit_price`. Os valores apresentados referem-se a pedidos entregues
e não são chamados de receita líquida.

### Product Affinity

Com `.env` configurado, execute as consultas read-only de Product Affinity:

```bash
python scripts/run_product_affinity.py
```

O pipeline exporta `product_affinity_metrics.csv`,
`product_affinity_summary.csv` e o sidecar
`product_affinity_metadata.json` em `data/analytics/`. O JSON registra o
fingerprint SHA-256 dos pares distintos `(order_id, product_id)` de pedidos
`delivered`, a versão do algoritmo e do dataset, a contagem de pares, o horário
ISO 8601 e o identificador da execução. Use `--overwrite` para substituir os
artefatos existentes. A página Product Affinity do dashboard lê somente os CSVs:

```bash
python scripts/run_product_affinity.py --overwrite
streamlit run src/commercegraph/dashboard/app.py
```

Cada par não ordenado aparece uma vez, com os IDs em ordem canônica. A unidade
de co-occurrence é o pedido entregue distinto; unidades e relações repetidas
`CONTAINS` dentro do mesmo pedido não aumentam a contagem. `support` é a
proporção de pedidos entregues que contêm ambos os produtos. `confidence A→B`
é essa co-occurrence dividida pelos pedidos entregues que contêm A; `confidence
B→A` usa os pedidos que contêm B. `lift` é `support / (proporção de pedidos com
A × proporção de pedidos com B)`. A consulta não produz pares para um produto
consigo mesmo nem produtos sem co-occurrence observada. Lift alto não demonstra
causalidade e pode ocorrer em pares raros; a análise não aplica um limite
mínimo de support.

### Product Recommendation Engine

O recommendation engine gera recomendações batch por cliente a partir dos
produtos distintos em seus pedidos `delivered` e das métricas do CSV
`product_affinity_metrics.csv`. Atualize Product Affinity antes da extração:

```bash
python scripts/run_product_affinity.py --overwrite
python scripts/run_product_recommendations.py
```

O pipeline consulta somente o histórico delivered atual e o catálogo de
produtos no Neo4j. As consultas são read-only; a página Streamlit consome
somente os CSVs exportados. Os arquivos padrão são
`product_recommendations.csv`, `product_recommendation_history.csv` e
`product_recommendation_metadata.csv`, em `data/analytics/`. Use `--overwrite`
para substituir os três arquivos de recomendação. Antes de usar as métricas de
Product Affinity, o pipeline verifica a existência dos CSVs e do sidecar,
valida as versões, a contagem e o fingerprint atual do Neo4j. Uma divergência,
metadata ausente/inválida ou versão não suportada bloqueia a geração. A
contagem salva de pedidos `delivered` continua sendo verificada separadamente.

Por padrão, pares precisam ocorrer em pelo menos dois pedidos delivered.
`--min-cooccurrence` torna o threshold configurável; o pipeline não o reduz
automaticamente se houver poucos candidatos. Ele é uma regra operacional de
filtragem, não uma garantia de significância estatística. O score de cada
associação direcional, em escala de 0 a 100, é:

```text
100 × (
    0.50 × confidence(A→B)
  + 0.30 × min(1, max(0, ln(lift) / ln(5)))
  + 0.20 × min(1, co-occurrence / 5)
)
```

Os pesos e caps podem ser configurados com `--confidence-weight`,
`--lift-weight`, `--cooccurrence-weight`, `--lift-cap` e
`--cooccurrence-cap`; os pesos de agregação também são configuráveis. Para um
candidato alcançado por mais de um produto do histórico:

```text
FinalScore = 0.70 × maior Association Score
           + 0.30 × média dos Association Scores
```

O score final não é uma probabilidade de compra: é um ranking heurístico, e os
pesos iniciais precisam ser avaliados posteriormente. Lift é limitado na
fórmula para não dominar o ranking; pares raros ainda podem produzir lift
instável. A recomendação é única por cliente/produto, exclui produtos já
comprados e registra as fontes de apoio. O desempate é determinístico:
score final decrescente, soma de co-occurrences de apoio decrescente e ID do
produto recomendado crescente. Se houver menos candidatos que o Top-N, o
resultado contém apenas os disponíveis e informa essa condição; não há fallback
para pares abaixo do threshold.

`--top-n` controla o máximo por cliente. Threshold, pesos e Top-N são gravados
no CSV de metadata. Para comparar experimentos sem sobrescrever resultados,
use diretórios diferentes:

```bash
python scripts/run_product_recommendations.py --min-cooccurrence 2 --output-dir data/analytics/threshold_2
python scripts/run_product_recommendations.py --min-cooccurrence 3 --output-dir data/analytics/threshold_3
streamlit run src/commercegraph/dashboard/app.py
```

O dashboard lê a saída padrão em `data/analytics/` e permite selecionar o
cliente e a quantidade de recomendações dentro do Top-N gerado.

### Create constraints - import

```bash
python scripts/import_to_aura.py
```

O import lê arquivos CSV locais e envia lotes parametrizados, utilizando `UNWIND`, por meio do driver oficial do Neo4j para Python. Essa abordagem funciona com o Aura, sem a necessidade de que o servidor de banco de dados acesse os arquivos locais do seu computador.

## 7. Validação

Após a importação, execute as consultas presentes em `cypher/03_validation.cypher` no Neo4j Browser. Confirme se todos os rótulos esperados existem, se os identificadores são únicos e se a contagem de relacionamentos é diferente de zero.

As consultas de descoberta e qualidade estão organizadas em
`cypher/queries/01_database_discovery/` e
`cypher/queries/02_data_quality/`. Consulte
[docs/DATABASE_DISCOVERY.md](docs/DATABASE_DISCOVERY.md) para o catálogo, as
instruções de execução e o estado de validação; nenhuma validação de execução
no Aura é presumida.

## 8. Regras de negócio

As consultas vão responder perguntas como:

1. Quais clientes realizam o maior número de pedidos?
2. Quais pares de produtos aparecem com mais frequência no mesmo pedido?
3. Quais produtos possuem as melhores avaliações?
4. Quais fornecedores oferecem a maior variedade de produtos?
5. Quais produtos poderiam ser recomendados a um cliente com base no comportamento de compra conjunta?

## 9. Dados e limitações

Todos os registros são fictícios. O gerador foi projetado para fins de aprendizado e demonstração em portfólios.

## 10. Roadmap

- [x] Definir o escopo do projeto e o esquema do grafo
- [x] Adicionar gerador determinístico de dados sintéticos
- [x] Adicionar importador para o Aura usando `UNWIND` em lotes
- [ ] Validar o grafo importado e registrar evidências no Neo4j Browser
- [ ] Adicionar conjunto de consultas de negócio e analisar planos de execução
- [ ] Documentar decisões de desempenho e solução de problemas
- [ ] Publicar a arquitetura final e capturas de tela dos resultados

## 11. Autor

- GitHub: [Vi-MaSSa](https://github.com/Vi-MaSSa)
- E-mail: [vinimassa100@gmail.com](mailto:vinimassa100@gmail.com)
- LinkedIn: [Vinicius Massagardi](https://www.linkedin.com/in/vinicius01/)
