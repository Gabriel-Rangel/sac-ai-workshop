---
name: sac-triagem
description: Padrao de triagem de chamados de SAC desta empresa usando AI Functions do Databricks. Use ao enriquecer tabelas de chamados/tickets com categoria, sentimento, urgencia, resumo e resposta sugerida.
---

# Triagem de SAC com AI Functions

Quando o usuario pedir para enriquecer/triar chamados de atendimento (SAC, tickets,
reclamacoes), siga este padrao da empresa.

## Convencoes
- Camadas: `*_bronze` (cru), `*_gold` (enriquecido), `*_serving` (synced p/ Lakebase).
- Colunas de IA sempre com sufixo `_ia`: `categoria_ia`, `sentimento_ia`, `urgencia_ia`,
  `resumo_ia`, `resposta_sugerida_ia`.
- Categorias padrao: `Faturamento`, `Entrega`, `Produto/Servico`, `Cancelamento`,
  `Acesso/Conta`, `Reembolso`, `Elogio/Duvida` (use `Outros` como fallback).
- Sentimento em pt-BR: `positivo` / `neutro` / `negativo` / `misto`.
- Urgencia: `alta` apenas para servico fora do ar/sem acesso, valor > R$500, tom juridico ou
  cancelamento explicito; `baixa` para duvidas/elogios; senao `media`.
- Modelo padrao de `ai_query`: `databricks-claude-haiku-4-5`.

## Padrao SQL
```sql
CREATE OR REPLACE TABLE <catalogo>.<schema>_gold.tickets_enriched AS
WITH ai AS (
  SELECT t.*,
    ai_classify(description, array('Faturamento','Entrega','Produto/Servico',
        'Cancelamento','Acesso/Conta','Reembolso','Elogio/Duvida')) AS categoria_ia,
    CASE ai_analyze_sentiment(description)
      WHEN 'positive' THEN 'positivo' WHEN 'negative' THEN 'negativo'
      WHEN 'neutral' THEN 'neutro' ELSE 'misto' END AS sentimento_ia,
    regexp_extract(ai_query('databricks-claude-haiku-4-5',
      concat('Responda APENAS JSON com "urgencia","resumo","resposta_sugerida". ',
             'Regra de urgencia: ... . Chamado: ', description)),
      '(?s)\\{.*\\}', 0) AS ia_json
  FROM <catalogo>.<schema>_bronze.tickets t
),
parsed AS (SELECT *, from_json(ia_json,
  'STRUCT<urgencia:STRING,resumo:STRING,resposta_sugerida:STRING>') AS j FROM ai)
SELECT *, coalesce(categoria_ia,'Outros') categoria_ia, j.urgencia AS urgencia_ia,
  j.resumo AS resumo_ia, j.resposta_sugerida AS resposta_sugerida_ia
FROM parsed;
```

## Boas praticas
- `ai_query` que retorna texto pode vir com cerca ```json — extraia o objeto com `regexp_extract(..., '(?s)\\{.*\\}', 0)` antes do `from_json`.
- Defina `ticket_id` como `NOT NULL` + `PRIMARY KEY` (necessario p/ synced table no Lakebase).
- Lotes grandes: rode como Job/assincrono para nao estourar timeout interativo.
