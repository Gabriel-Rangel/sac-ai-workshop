-- ============================================================================
-- Lab 01 · Popular o Lakebase (OLTP) — rode no EDITOR SQL da instancia Lakebase
-- ============================================================================
-- Cria e popula a tabela transacional `tickets_raw` (~100 chamados pt-BR) no SEU schema
-- (nao em public). 100% no Postgres — o dado nasce no OLTP.
-- ----------------------------------------------------------------------------

-- 👉 ALTERE <seu_usuario> (2x) pelo seu schema (parte antes do @, com _ no lugar de . e -)
CREATE SCHEMA IF NOT EXISTS "<seu_usuario>";
SET search_path TO "<seu_usuario>";   -- tickets_raw (nao-qualificado) cai no seu schema

CREATE TABLE IF NOT EXISTS tickets_raw (
  ticket_id      TEXT PRIMARY KEY,
  created_at     TIMESTAMP,
  customer_name  TEXT,
  customer_email TEXT,
  customer_id    TEXT,
  channel        TEXT,
  product        TEXT,
  subject        TEXT,
  description    TEXT,
  status         TEXT,
  resolution     TEXT
);

TRUNCATE tickets_raw;

INSERT INTO tickets_raw
WITH cfg AS (
  SELECT
    ARRAY['Ana','Bruno','Carla','Diego','Eduarda','Felipe','Gabriela','Henrique','Isabela',
          'Joao','Larissa','Marcos','Natalia','Otavio','Patricia','Rafael','Sofia','Thiago',
          'Vanessa','William','Camila','Lucas'] AS primeiros,
    ARRAY['Silva','Santos','Oliveira','Souza','Lima','Pereira','Ferreira','Costa','Rodrigues',
          'Almeida','Nascimento','Carvalho','Araujo','Ribeiro','Gomes'] AS sobrenomes,
    ARRAY['email','chat','telefone','app','whatsapp'] AS canais,
    ARRAY['Plano Movel','Internet Fibra','TV por Assinatura','Aplicativo','Loja Online',
          'Cartao Fidelidade','Conta Digital'] AS produtos
),
base AS (
  SELECT
    i,
    (i % 6)            AS cat_idx,
    (i % 22)           AS nm_i,
    (i % 15)           AS sn_i,
    (i % 5)            AS ch_i,
    (i % 7)            AS pr_i,
    50 + (i * 37 % 1150) AS valor,
    2  + (i * 13 % 28)   AS dias,
    (i * 7 % 100)      AS st_r,
    (i % 3)            AS tx_i,
    TIMESTAMP '2025-09-01 08:00:00'
      + ((i * 7 % 270) || ' days')::interval
      + ((i % 24)      || ' hours')::interval AS created_at
  FROM generate_series(1, 100) AS i
),
joined AS (
  SELECT b.*,
    c.primeiros[b.nm_i + 1] AS pnome,
    c.sobrenomes[b.sn_i + 1] AS snome,
    c.canais[b.ch_i + 1]     AS channel,
    c.produtos[b.pr_i + 1]   AS product
  FROM base b CROSS JOIN cfg c
),
typed AS (
  SELECT *,
    CASE cat_idx
      WHEN 0 THEN (ARRAY['Cobranca indevida na fatura','Fatura com valor errado','Cobranca duplicada'])[tx_i+1]
      WHEN 1 THEN (ARRAY['Pedido nao chegou','Atraso na entrega','Produto entregue errado'])[tx_i+1]
      WHEN 2 THEN (ARRAY['Internet instavel','Servico fora do ar','Produto com defeito'])[tx_i+1]
      WHEN 3 THEN (ARRAY['Quero cancelar o servico','Pedido de cancelamento','Cancelar assinatura'])[tx_i+1]
      WHEN 4 THEN (ARRAY['Nao consigo acessar minha conta','Esqueci a senha','Conta bloqueada'])[tx_i+1]
      ELSE        (ARRAY['Solicitacao de reembolso','Cade meu estorno?','Reembolso nao caiu'])[tx_i+1]
    END AS subject,
    CASE cat_idx
      WHEN 0 THEN (ARRAY[
        'Recebi a fatura deste mes com um valor de R$ ' || valor || ' que nao reconheco. Preciso entender essa diferenca urgentemente.',
        'Fui cobrado duas vezes pelo mesmo servico de ' || product || '. Quero o estorno da cobranca duplicada o quanto antes.',
        'Minha fatura veio com uma taxa de R$ ' || valor || ' que ninguem me explicou. Isso e um absurdo, nunca contratei isso.'])[tx_i+1]
      WHEN 1 THEN (ARRAY[
        'Fiz um pedido ha ' || dias || ' dias e ate agora nada chegou. O rastreamento esta parado. Ja paguei e preciso com urgencia.',
        'O prazo era de 5 dias uteis e ja se passaram ' || dias || ' dias. Ninguem me da uma posicao. Estou muito insatisfeito.',
        'Recebi um produto diferente do que comprei na ' || product || '. Quero a troca imediata.'])[tx_i+1]
      WHEN 2 THEN (ARRAY[
        'Minha ' || product || ' cai toda hora ha ' || dias || ' dias. Trabalho de casa e isso me prejudica muito. Ja reiniciei tudo.',
        'O servico de ' || product || ' esta completamente fora do ar desde ontem. Quando volta? Pago por algo que nao funciona.',
        'O aparelho que comprei parou de funcionar em menos de uma semana. Quero acionar a garantia.'])[tx_i+1]
      WHEN 3 THEN (ARRAY[
        'Quero cancelar meu ' || product || ' imediatamente. Nao estou satisfeito e nao quero mais ser cobrado. Como faco?',
        'Ja pedi o cancelamento duas vezes e continuo sendo cobrado. Isso e inadmissivel.',
        'Solicito o cancelamento da assinatura ainda hoje, sem multa, conforme meus direitos.'])[tx_i+1]
      WHEN 4 THEN (ARRAY[
        'Estou tentando entrar no ' || product || ' e diz que a senha esta errada. Redefini e nao recebo o e-mail. Preciso de ajuda.',
        'Minha conta foi bloqueada do nada e nao consigo acessar nada. Tenho contas a pagar, e urgente.',
        'O app pede uma verificacao que nunca chega no meu celular. Estou sem acesso ha ' || dias || ' dias.'])[tx_i+1]
      ELSE (ARRAY[
        'Cancelei a compra e prometeram o reembolso de R$ ' || valor || ' em 7 dias. Ja faz ' || dias || ' dias e nada. Quero meu dinheiro.',
        'Pedi o estorno de uma cobranca indevida e ate agora nao recebi. Quanto tempo mais vou esperar?',
        'Aguardo o reembolso de R$ ' || valor || ' ha ' || dias || ' dias. Inaceitavel a demora.'])[tx_i+1]
    END AS description,
    CASE WHEN st_r < 45 THEN 'resolvido' WHEN st_r < 60 THEN 'fechado'
         WHEN st_r < 80 THEN 'em_andamento' ELSE 'aberto' END AS status
  FROM joined
)
SELECT
  'TCK-' || lpad(i::text, 5, '0'),
  created_at,
  pnome || ' ' || snome,
  lower(pnome || '.' || snome || '@email.com.br'),
  'CUST-' || (1000 + (i * 53 % 9000))::text,
  channel, product, subject, description, status,
  CASE WHEN status IN ('resolvido','fechado') THEN (ARRAY[
      'Identificamos a cobranca indevida e o estorno de R$ ' || valor || ' foi processado (ate 2 dias uteis). Desculpe o transtorno.',
      'Reenviamos o pedido com prioridade, entrega em 48h sem custo. Aplicamos um cupom de cortesia.',
      'Realizamos a troca e o servico foi normalizado pela equipe tecnica. Garantia estendida por 6 meses.',
      'Cancelamento efetivado sem multa, sem novas cobrancas. Confirmacao enviada por e-mail.',
      'Conta desbloqueada e senha redefinida. Orientamos como evitar o bloqueio no futuro.',
      'O reembolso de R$ ' || valor || ' foi creditado no seu meio de pagamento em ate 2 dias uteis. Desculpe a demora.'])[cat_idx+1]
  ELSE NULL END
FROM typed;

-- Verificacao
SELECT status, count(*) AS qtd FROM tickets_raw GROUP BY status ORDER BY qtd DESC;
