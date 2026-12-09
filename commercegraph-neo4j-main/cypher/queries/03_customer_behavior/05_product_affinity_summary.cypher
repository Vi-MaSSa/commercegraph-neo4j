// Objective: Count all delivered orders used as the Product Affinity denominator.
MATCH (o:Order {status: 'delivered'})
RETURN count(o) AS total_delivered_orders;
