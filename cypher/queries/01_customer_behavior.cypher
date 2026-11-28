// Top customers by number of orders
MATCH (c:Customer)-[:PLACED]->(o:Order)
RETURN c.customer_id, c.name, count(o) AS total_orders
ORDER BY total_orders DESC
LIMIT 10;

//Clientes sem pedidos
MATCH (c:Customer)
WHERE NOT (c)-[:PLACED]->(:Order)
RETURN count(c) AS customers_without_orders;

//Pedidos sem Clientes
MATCH (o:Order)
WHERE NOT (:Customer)-[:PLACED]->(o)
RETURN count(o) AS orders_without_customers;

//Contar numero de nodes (nós)
MATCH (n)
RETURN count(n) AS total_nodes;

//Contar numero de relacionamentos
MATCH ()-[r]->()
RETURN count(r) AS total_relationships;

//Produtos sem fornecedores
MATCH (p:Product)
WHERE NOT (:Supplier)-[:SUPPLIES]->(p)
RETURN count(p) AS products_without_suppliers;

//Quais labels existem
MATCH (n)
UNWIND labels(n) AS label
RETURN
    label,
    count(*) AS total
ORDER BY total DESC;

//Quais relacionamentos existem
MATCH (a)-[r]->(b)
RETURN
    labels(a) AS origem,
    type(r) AS relacionamento,
    labels(b) AS destino,
    count(r) AS quantidade
ORDER BY quantidade DESC;

//Quais propriedades cada entidade possui
MATCH (n)
RETURN
    labels(n) AS entidade,
    keys(n) AS propriedades,
    n
LIMIT 20;

//Investigar entidade específica
MATCH (c:Customer)
RETURN c
LIMIT 5;

MATCH (o:Order)
RETURN o
LIMIT 5;

MATCH (p:Product)
RETURN p
LIMIT 5;

//Entender como entidades se conectam
MATCH (c:Customer)-[:PLACED]->(o:Order)
RETURN c, o
LIMIT 10;

//Como um cliente se conecta a um pedido
MATCH (c:Customer)-[:PLACED]->(o:Order)
      -[:CONTAINS]->(p:Product)
RETURN c, o, p
LIMIT 10;