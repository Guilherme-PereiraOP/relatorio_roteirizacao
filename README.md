# Painel de roteirização | Azure Databricks Apps

Este pacote não inclui dados do CSV, credenciais, tokens ou ID fixo de Warehouse. O painel foi recriado a partir da estrutura do protótipo. A consulta é feita no clique em **Atualizar** e as análises são calculadas no navegador. Não é necessário instalar Python para usar o painel.

## 1. Configure o app

1. No app `painel-roteirizacao`, abra **Settings > Resources > Add resource > SQL warehouse**. Selecione o Warehouse já testado, permissão **Can use** e chave **`sql-warehouse`**. O `app.yaml` usa essa chave para obter o ID automaticamente.
2. Peça ao responsável pelo Unity Catalog que conceda à **identidade do app** `USE CATALOG`, `USE SCHEMA` e `SELECT` na view, conforme necessário. Seu login OAuth pessoal não é reutilizado. O Databricks injeta as credenciais da identidade do app no ambiente de execução.
3. Este pacote usa **autorização do app**, não autorização em nome do usuário. Todos que puderem abrir o app poderão consultar o mesmo conjunto de dados permitido à identidade do app, inclusive o detalhe de placas. Os filtros do painel não são controle de acesso. Não compartilhe antes de validar esse modelo com o responsável pelos dados; se o acesso precisar variar por usuário, adapte a autorização antes de compartilhar.

## 2. Confirme o esquema da view

No SQL Editor, execute:

```sql
DESCRIBE TABLE brewdat_uc_saz_business_dev.log_distribuicao.vw_relatorio_romaneio;
```

Compare com `COLUMNS` em `app.py`. A lista foi baseada no CSV do protótipo; o esquema e a granularidade da view não foram confirmados. Se os nomes forem diferentes, ajuste a projeção SQL em `app.py` para devolver as colunas na mesma ordem de `COLUMNS`, com os nomes esperados. Confirme também se `route_date` é uma data ou timestamp, se os percentuais estão na escala 0–100 e se `avg_route_time_min` está em minutos. Não altere a ponderação dos KPIs sem validar a regra de negócio.

## 3. Publique e teste

1. Extraia o ZIP. Coloque `app.py`, `index.html`, `requirements.txt` e `app.yaml` na raiz da pasta de deploy. Use uma pasta do workspace ou um repositório corporativo aprovado. Não suba a base nem o HTML antigo com dados incorporados. Se usar Git privado, configure a credencial Git no Databricks, não nos arquivos.
2. Com o compute ativo, clique em **Deploy** e selecione a origem. A rota `/health` verifica se o serviço iniciou; ela não valida a conexão SQL.
3. Abra o link do app. Escolha um período em que você sabe que há dados e clique em **Atualizar**. Confira contagem, ocupação e utilização contra a view antes de compartilhar. Se o recorte exceder 50.000 registros, a API pede um período menor em vez de mostrar indicadores incompletos.
4. Se houver erro, consulte os logs do app e verifique a chave `sql-warehouse`, as permissões da identidade do app e as colunas da view. Após a validação, use **Share** e conceda **Can use** no app somente ao grupo aprovado.

Referências oficiais: [Configuração app.yaml](https://learn.microsoft.com/en-us/azure/databricks/dev-tools/databricks-apps/app-runtime), [Recurso SQL Warehouse](https://learn.microsoft.com/en-us/azure/databricks/dev-tools/databricks-apps/sql-warehouse), [Autorização do app](https://learn.microsoft.com/en-us/azure/databricks/dev-tools/databricks-apps/auth).
