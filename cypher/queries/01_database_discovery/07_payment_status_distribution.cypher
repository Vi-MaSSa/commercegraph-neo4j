/*
 * PROJECT: CommerceGraph
 * QUERY: Payment Status Distribution
 * CATEGORY: Database Discovery
 *
 * PURPOSE:
 * Count payments by status and calculate each status share of all payments.
 *
 * OUTPUT GRAIN:
 * One row per Payment.status value, including a null status group if present.
 *
 * ENTITIES:
 * Payment.
 *
 * RELATIONSHIPS:
 * None.
 *
 * INTERPRETATION:
 * Percentages describe the observed payment status distribution; they do not
 * classify any status as a business error.
 *
 * NOTES:
 * Counts Payment nodes and does not infer a payment outcome from Order.status.
 */

MATCH (payment:Payment)
WITH
    payment.status AS payment_status,
    count(payment) AS total_payments
WITH
    collect({
        status: payment_status,
        total_payments: total_payments
    }) AS groups,
    sum(total_payments) AS grand_total
UNWIND groups AS g
RETURN
    g.status AS payment_status,
    g.total_payments AS total_payments,
    round(g.total_payments * 10000.0 / grand_total) / 100.0 AS percentage
ORDER BY total_payments DESC;