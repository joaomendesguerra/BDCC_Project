# Databricks notebook source
# /// script
# [tool.databricks.environment]
# environment_version = "6"
# ///
# MAGIC %md
# MAGIC # 04_benchmark 
# MAGIC ## Q4: Which design performs best for the bank’s two workloads?
# MAGIC
# MAGIC **Rascunho (03/12).** Ainda não foi corrido. Os erros corrigem-se ao executar célula a célula.
# MAGIC
# MAGIC | Workload | O que se mede | Configurações comparadas |
# MAGIC | --- | --- | --- |
# MAGIC | **W1 — daily close de D a C2** | Close final de 31/01 a C2 (uma linha por banco e moeda, com `blocking_case_count` e `sign_off_decision`, igual a `<tag>_daily_close_final` da Q3) | CSV · Parquet simples · Parquet particionado por data |
# MAGIC | **W2 — trace de 7 dias a C2** | Casos não resolvidos por dia de pagamento, 25–31/01 (a tabela da Q3.3) | Baseline: recalcular a partir das fontes · Melhorado: ler um snapshot da reconciliação já materializado, particionado por `payment_day` |
# MAGIC
# MAGIC **Como se liga ao resto do pipeline**
# MAGIC - A lógica do close é **a mesma** do `02_reconciliation` (Q2) e da Q3. Só muda **de onde se leem os dados** (um fator de cada vez).
# MAGIC - A correção é provada contra as tabelas do grupo: `<tag>_daily_close_final` (W1) e `<tag>_exception_queue` (W2).
# MAGIC   Usa-se a `daily_close_final` (a tabela que o enunciado pede), não a `daily_close` intermédia da Q2.
# MAGIC - Este notebook **só lê** as tabelas do grupo. Escreve apenas no Volume `q4` e em tabelas com prefixo `q4_`.
# MAGIC
# MAGIC **Regras de medição (P3/TP3, P4/TP4)**
# MAGIC 1. Correção antes de velocidade: cada configuração tem de dar exatamente o mesmo resultado.
# MAGIC 2. O cronómetro envolve uma execução completa: construir a query **e** a ação que traz o resultado (`collect`). As verificações ficam fora do cronómetro.
# MAGIC 3. Um warm-up por configuração (não contado), depois ≥ 3 execuções em ordem rodada. Reporta-se a mediana.
# MAGIC 4. Regista-se o tamanho do input, o ambiente e as condições de cache.

# COMMAND ----------

# MAGIC %md ## 0. Parâmetros e ambiente

# COMMAND ----------

from datetime import date, timedelta, datetime, timezone
from pathlib import Path
from statistics import median
from time import perf_counter

from pyspark.sql import functions as F

spark.conf.set("spark.sql.session.timeZone", "UTC")   # dias UTC, como na Q2 (lição do P4: o fuso muda a data)

dbutils.widgets.text("dataset", "full_F")
DATASET = dbutils.widgets.get("dataset")
assert DATASET in ("development_F", "full_F")
TAG = "full" if DATASET == "full_F" else "dev"

SCHEMA = "workspace.bdcc_f"
RAW = f"/Volumes/workspace/bdcc_f/raw/{DATASET}"    # CSV originais (os mesmos do 00_setup)
#spark.sql(f"CREATE VOLUME IF NOT EXISTS {SCHEMA}.q4")
BENCH = f"/Volumes/workspace/bdcc_f/raw/q4/{DATASET}"    # cópias Parquet criadas aqui
PLAIN = f"{BENCH}/plain"
BY_DATE = f"{BENCH}/by_date"

D = "2026-01-31"            # dia de pagamento alvo
W0 = "2026-01-25"           # início da janela de 7 dias
CUTOFF = "C2"               # os dois workloads são pedidos a C2

# As 7 fontes usadas pela Q2 (campaigns e tickets excluídos na Q1)
SOURCES = ["gateway_requests", "processor_events", "refund_events", "settlement_lines",
           "reference_mappings", "terminal_assignments", "delivery_manifests"]
MOVEMENTS = ["processor_events", "refund_events", "settlement_lines", "reference_mappings"]
SMALL = ["terminal_assignments", "delivery_manifests"]     # pequenas: não se particionam (ficheiros pequenos, TP4)

print(f"dataset={DATASET} D={D} janela={W0}..{D} cutoff={CUTOFF}")

# COMMAND ----------

# MAGIC %md
# MAGIC Interpretação dos resultados: os parâmetros estão certos: dados completos (full_F), dia 31/01, janela de 25 a 31/01, cutoff C2.

# COMMAND ----------

# Registo do ambiente (para o relatório). Algumas configurações não podem ser lidas em serverless.
def conf(key):
    try:
        return spark.conf.get(key)
    except Exception as e:
        return f"n/a ({type(e).__name__})"

ENV = {
    "spark_version": spark.version,
    "compute": "Databricks Free Edition, serverless",
    "runtime_tag": conf("spark.databricks.clusterUsageTags.sparkVersion"),
    "disk_cache": conf("spark.databricks.io.cache.enabled"),
    "session_timezone": conf("spark.sql.session.timeZone"),
    "started_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
}
for k, v in ENV.items():
    print(f"{k:18s} {v}")

# COMMAND ----------

# MAGIC %md
# MAGIC Interpretação de resultados: definição do ambiente, isto é o "execution environment".
# MAGIC
# MAGIC |Valor | Significado|
# MAGIC |---|---|
# MAGIC |`compute`->`serverless`| os computadores são geridos pelos Databricks, não escolhemos quantos nem quais são utilizados|
# MAGIC |`runtime_tag`,`disk_cache`-> n/a| o serverles não nos deixa ver estas configurações, não é erro de código|
# MAGIC |`session_timezone`->UTC | as datas são calculadas em UTC|
# MAGIC
# MAGIC O `disk_cache` n/a tem uma consequência para o relatório. O enunciado pede para documentar as "cache conditions", e nós não conseguimos ver nem desligar a cache no serverless. A forma honesta de lidar com isso é:
# MAGIC - fazer 1 aquecimento antes de medir, para todas as configurações partirem de um estado "quente";
# MAGIC - rodar a ordem das execuções, para nenhuma configuração ser sempre a primeira ou a última;
# MAGIC - escrever no relatório exatamente isto: "cache do serverless não observável nem controlável; medições a quente, após um warm-up, em ordem rodada."

# COMMAND ----------

# Teste de permissões de leitura (pode apagar-se depois)
print("CSV no Volume raw:", spark.read.option("header", True).csv(f"{RAW}/delivery_manifests.csv").count(), "linhas")
print("Tabela da Q3:", spark.table(f"{SCHEMA}.{TAG}_daily_close_final").count(), "linhas")

# COMMAND ----------

# MAGIC %md
# MAGIC Interpretação dos resultados: conseguimos ler os CSV (830 entregas, como na Q1) e as tabelas dos colegas (18 linhas = 9 closes × 2 cutoffs). Não há mais problemas de permissões.

# COMMAND ----------

# MAGIC %md
# MAGIC ## 1. Preparar os três layouts
# MAGIC
# MAGIC | Layout | Como fica guardado |
# MAGIC | --- | --- |
# MAGIC | **CSV** | Os ficheiros originais do Volume `raw`, lidos com tudo como texto (igual ao `00_setup`) |
# MAGIC | **Parquet simples** | Cópia exata do CSV em Parquet (Snappy), mesmas colunas, todas STRING |
# MAGIC | **Parquet por data** | Mesma cópia, mas numa pasta por dia (`part_date=AAAA-MM-DD`) |
# MAGIC
# MAGIC Não se usam as tabelas bronze da Q2: são **Delta** (Parquet + transaction log). CSV vs Delta muda mais do que
# MAGIC o formato (TP4, slide 17). Os tipos ficam STRING em todos os layouts para que só mude a representação.
# MAGIC
# MAGIC **Chave de partição, por fonte.** É a data que a regra de negócio usa:
# MAGIC - `gateway_requests` → dia UTC do `request_timestamp` (é o dia de pagamento).
# MAGIC - processor, refunds, settlement, mappings → dia UTC do `effective_at`. Um `effective_at` inválido dá data nula e fica
# MAGIC   na pasta `__HIVE_DEFAULT_PARTITION__`. Estas linhas têm de continuar acessíveis porque geram o motivo
# MAGIC   `CAPTURE_INVALID_EFFECTIVE_AT`.
# MAGIC - terminal assignments e manifests: pequenas, ficam como Parquet simples.
# MAGIC
# MAGIC `repartition("part_date")` antes de escrever junta cada dia num só ficheiro. Sem isso, cada tarefa escreveria um
# MAGIC ficheiro por dia, o que dá centenas de ficheiros pequenos (TP4, slide 25).

# COMMAND ----------

PART_EXPR = {
    "gateway_requests": "to_date(try_cast(request_timestamp AS TIMESTAMP))",
    **{s: "to_date(try_cast(effective_at AS TIMESTAMP))" for s in MOVEMENTS},
}

def read_csv(src):
    return (spark.read.option("header", True)
            .option("inferSchema", False)          # tudo STRING, como no 00_setup
            .csv(f"{RAW}/{src}.csv"))

REBUILD = False   # True para reescrever as cópias (por exemplo, depois de mudar a regra de partição)
prep_seconds = {}

for src in SOURCES:
    plain_dst, date_dst = f"{PLAIN}/{src}", f"{BY_DATE}/{src}"
    if REBUILD or not Path(plain_dst).exists():
        t0 = perf_counter()
        read_csv(src).write.mode("overwrite").option("compression", "snappy").parquet(plain_dst)
        prep_seconds[(src, "plain")] = perf_counter() - t0
    if src in PART_EXPR and (REBUILD or not Path(date_dst).exists()):
        t0 = perf_counter()
        (read_csv(src)
         .withColumn("part_date", F.expr(PART_EXPR[src]))
         .repartition("part_date")
         .write.mode("overwrite").option("compression", "snappy")
         .partitionBy("part_date").parquet(date_dst))
        prep_seconds[(src, "by_date")] = perf_counter() - t0

for (src, layout), s in prep_seconds.items():
    print(f"escrita {layout:8s} {src:22s} {s:7.1f} s")

# COMMAND ----------

# MAGIC %md
# MAGIC Escrever por data custa mais, cerca de 1,5 a 2 vezes. Isto acontece porque o Spark tem de fazer trabalho extra:
# MAGIC - calcular a coluna part_date em cada linha;
# MAGIC - fazer o repartition, ou seja, redistribuir as linhas entre os computadores para que as de cada dia fiquem juntas. Esta troca de dados entre máquinas chama-se shuffle e é das operações mais caras no Spark;
# MAGIC - escrever uma pasta e um ficheiro por cada dia.
# MAGIC
# MAGIC Isto é o primeiro trade-off da tua Q4: o formato por data custa mais a preparar; só compensa se as consultas depois ganharem tempo suficiente.
# MAGIC
# MAGIC As tabelas pequenas demoram 2,0 s, mesmo tendo só 830 linhas. Esse tempo não depende da quantidade de dados: é o custo fixo de qualquer operação no Spark (planear, lançar tarefas, abrir e fechar ficheiros). Vamos voltar a este conceito quando analisarmos os benchmarks.
# MAGIC
# MAGIC Um aviso honesto: cada escrita foi feita uma só vez, por isso estes tempos são indicativos. Não seguem as regras de medição (aquecimento + 3 execuções). Servem para descrever o custo de preparação, não para tirar conclusões firmes.

# COMMAND ----------

# MAGIC %md
# MAGIC ### 1.1 Inventário: linhas, ficheiros e bytes por layout
# MAGIC Bytes guardados ≠ bytes lidos por uma query. Os bytes **elegíveis** são os das pastas de datas que a query do W1
# MAGIC pode precisar; o resto pode ser saltado pelo partition pruning.

# COMMAND ----------

def files_of(path, pattern):
    p = Path(path)
    if p.is_file():
        return [p]
    return [f for f in p.rglob(pattern) if f.is_file()]

def part_value(f):
    for part in f.parts:
        if part.startswith("part_date="):
            return part.split("=", 1)[1]
    return None

# Intervalos de datas que o W1 usa (ver secção 2: predicados de data)
W1_LO_GW, W1_HI_GW = D, D
W1_LO_MV = (date.fromisoformat(D) - timedelta(days=1)).isoformat()
W1_HI_MV = (date.fromisoformat(D) + timedelta(days=2)).isoformat()       # dia do C2

def eligible(src, files):
    if src not in PART_EXPR:
        return files
    lo, hi = (W1_LO_GW, W1_HI_GW) if src == "gateway_requests" else (W1_LO_MV, W1_HI_MV)
    keep = []
    for f in files:
        v = part_value(f)
        if v is not None and lo <= v <= hi:
            keep.append(f)
        elif src == "processor_events" and v == "__HIVE_DEFAULT_PARTITION__":
            keep.append(f)                       # capturas com effective_at inválido (bad_ts)
    return keep

inventory = []
for src in SOURCES:
    rows = spark.read.parquet(f"{PLAIN}/{src}").count()
    for layout, path, pattern in [("CSV", f"{RAW}/{src}.csv", "*.csv"),
                                  ("Parquet simples", f"{PLAIN}/{src}", "*.parquet"),
                                  ("Parquet por data", f"{BY_DATE}/{src}" if src in PART_EXPR else f"{PLAIN}/{src}", "*.parquet")]:
        fs = files_of(path, pattern)
        el = eligible(src, fs) if layout == "Parquet por data" else fs
        inventory.append((src, layout, rows, len(fs), sum(f.stat().st_size for f in fs),
                          len(el), sum(f.stat().st_size for f in el)))

inv = spark.createDataFrame(inventory, "source string, layout string, rows long, files long, bytes long, "
                                       "eligible_files long, eligible_bytes long")
display(inv.orderBy("source", "layout"))
display(inv.groupBy("layout").agg(F.sum("rows").alias("rows"), F.sum("files").alias("files"),
                                  (F.sum("bytes") / 1e6).alias("MB"),
                                  F.sum("eligible_files").alias("eligible_files"),
                                  (F.sum("eligible_bytes") / 1e6).alias("eligible_MB")))

# COMMAND ----------

# MAGIC %md
# MAGIC Em cada fonte, os três formatos têm exatamente o mesmo número de linhas, e os números batem com a Q1: gateway 2 524 750, processor 5 232 927, e assim por diante. No total são 16 178 464 linhas em cada formato. Nada se perdeu na conversão.
# MAGIC
# MAGIC |Fonte	|CSV	|Parquet simples	|Redução|
# MAGIC |---|---|---|---|
# MAGIC |Gateway|	531 MB|	84 MB|	6,3×|
# MAGIC |Processor|	851 MB|	136 MB|	6,2×|
# MAGIC |Mappings|	727 MB|	136 MB|	5,3×|
# MAGIC |Settlement|	449 MB|	85 MB|	5,3×|
# MAGIC |Refunds|	73 MB|	17 MB|	4,4×|
# MAGIC |Total|	2 632 MB|	459 MB|	5,7×|
# MAGIC
# MAGIC O Parquet ocupa muito menos espaço. Os mesmos dados ocupam 5,7 vezes menos. São as três razões que estudaste: o Parquet é binário (não guarda texto com vírgulas), guarda coluna a coluna, e assim valores parecidos ficam juntos, e é comprimido (Snappy). Menos bytes no disco significa menos bytes a ler em cada consulta.
# MAGIC
# MAGIC Quantos ficheiros cada um dos formatos tem:
# MAGIC - CSV: 7 ficheiros, um por fonte.
# MAGIC - Parquet simples: 43 ficheiros, 8 por cada fonte grande. O Spark grava em paralelo: cada computador escreve o seu próprio ficheiro.
# MAGIC - Parquet por data: 162 ficheiros, um por dia: 31 no gateway (1 a 31 de janeiro), 31 a 33 nas outras fontes. As fontes de movimentos têm alguns dias de fevereiro, e o processor tem ainda a pasta das datas inválidas.
# MAGIC
# MAGIC Repara num pormenor: o formato por data ocupa até um pouco menos do que o simples (437 MB contra 459 MB). A explicação provável é que, com as linhas de cada dia juntas, os valores vizinhos são mais parecidos, e o Snappy comprime melhor.
# MAGIC
# MAGIC O mais importante: o que o W1 precisa de ler
# MAGIC
# MAGIC |Formato	|Ficheiros a ler	|MB a ler|
# MAGIC |---|---|---|
# MAGIC |CSV	|7	|2 632 MB (tudo)|
# MAGIC |Parquet simples|	43	|459 MB (tudo)|
# MAGIC |Parquet por data|	16|	73 MB|
# MAGIC
# MAGIC Com as pastas por data, o close de 31/01 só precisa de 16% dos bytes do Parquet simples, e de menos de 3% dos bytes do CSV. Por fonte:
# MAGIC
# MAGIC - gateway: 1 ficheiro de 162, o do dia 31/01. Tem 9,5 MB, cerca de 3 vezes mais do que um dia normal (que ronda os 3 MB). Bate com o que a Q3 viu: o dia D tem muito mais pagamentos do que os outros;
# MAGIC - processor: 4 ficheiros (30/01 a 02/02, mais a pasta das datas inválidas que guardámos de propósito);
# MAGIC - mappings: 2 ficheiros; refunds e settlement: 3 cada.
# MAGIC
# MAGIC Isto ainda não é a velocidade, é o potencial. Mostra quanto o Spark pode saltar. Se o tempo vai de facto descer na mesma proporção, só o benchmark diz, porque, como falámos, o close também gasta tempo em joins e agrupamentos que não dependem do formato.
# MAGIC
# MAGIC Os trade-offs já visíveis:
# MAGIC
# MAGIC ||Ganha|	Perde|
# MAGIC |---|---|---|
# MAGIC |Parquet vs CSV|	5,7× menos espaço e muito menos para ler| tem de ser criado primeiro (cerca de 28 s)|
# MAGIC |Por data vs simples|	pode ler só 73 MB em vez de 459 MB|	escrita mais lenta (cerca de 38 s, por causa do shuffle) e 162 ficheiros em vez de 43|
# MAGIC

# COMMAND ----------

# MAGIC %md
# MAGIC ## 2. A query: o close da Q2/Q3, a ler de qualquer layout
# MAGIC
# MAGIC `register_layout` cria uma temp view por fonte (`csv_gateway_requests`, `plain_...`, `by_date_...`).
# MAGIC Nos layouts sem pastas, `part_date` é calculada com a **mesma expressão**. Assim o texto SQL é idêntico nos três
# MAGIC layouts e só o layout físico muda.
# MAGIC
# MAGIC `build_recon` é o SQL do `02_reconciliation` (secções 1–6), com duas diferenças:
# MAGIC 1. Os nomes das tabelas vêm do layout.
# MAGIC 2. Há **predicados explícitos de data** em `part_date`, para o Spark poder saltar pastas:
# MAGIC    - gateway: `part_date BETWEEN window_start AND D` (o mesmo filtro que a Q2 aplica aos pagamentos);
# MAGIC    - movimentos: `part_date BETWEEN window_start − 1 dia AND dia do cutoff`;
# MAGIC    - capturas com timestamp inválido (`bad_ts`): `part_date IS NULL` (equivalente exato a `try_cast(...) IS NULL`).
# MAGIC
# MAGIC Pressuposto do limite inferior: um movimento ligado nunca é efetivo antes do dia do pagamento, e o settlement é
# MAGIC registado até 1 dia depois do `effective_at`. Verificou-se no extrato de desenvolvimento. Na full release, a prova
# MAGIC é a igualdade com as tabelas do grupo (secção 3), que foram calculadas **sem** estes predicados.
# MAGIC
# MAGIC `daily_close_final` e `trace` reproduzem as regras da Q3: uma linha com `dq_issue` gera um caso por motivo; as
# MAGIC outras linhas não MATCHED geram um caso com o nome do estado; só PENDING não bloqueia.

# COMMAND ----------

TRANSPORT = {"source_row_id", "delivery_id", "part_date"}   # não fazem parte do conteúdo de negócio

def register_layout(layout):
    for src in SOURCES:
        if layout == "csv":
            df = read_csv(src)
        elif layout == "plain" or src in SMALL:
            df = spark.read.parquet(f"{PLAIN}/{src}")
        else:                                              # by_date
            df = spark.read.parquet(f"{BY_DATE}/{src}")
        if src in PART_EXPR and "part_date" not in df.columns:
            df = df.withColumn("part_date", F.expr(PART_EXPR[src]))
        df.createOrReplaceTempView(f"{layout}_{src}")


def build_recon(layout, w0, d, cut_name):
    """SQL do 02_reconciliation para um cutoff e uma janela [w0, d]. Devolve um DataFrame (lazy)."""
    ts = (date.fromisoformat(d) + timedelta(days={"C1": 1, "C2": 2}[cut_name])).isoformat() + "T08:00:00Z"
    ts_day = ts[:10]
    mv_lo = (date.fromisoformat(w0) - timedelta(days=1)).isoformat()

    def T(src):                       # fonte do layout
        return f"{layout}_{src}"

    def V(name):                      # vista intermédia, com prefixo do layout para não colidir
        return f"q4_{layout}_{name}"

    def view(name, sql):
        spark.sql(sql).createOrReplaceTempView(V(name))

    def available(src, ts_col, lo=None, hi=None):
        prune = f"AND s.part_date BETWEEN DATE '{lo}' AND DATE '{hi}'" if lo else ""
        return f"""
          SELECT s.* FROM {T(src)} s
          JOIN {T('delivery_manifests')} m
            ON m.source_table = '{src}' AND m.delivery_id = s.delivery_id
          WHERE try_cast(m.delivered_at AS TIMESTAMP) <= TIMESTAMP '{ts}'
            AND try_cast(s.{ts_col} AS TIMESTAMP) <= TIMESTAMP '{ts}'
            {prune}"""

    def latest(src, key):
        cols = ", ".join(c for c in spark.table(T(src)).columns if c not in TRANSPORT)
        k = ", ".join(key)
        return f"""
          WITH a AS ({available(src, 'effective_at', mv_lo, ts_day)}),
          payloads AS (
            SELECT {cols}, collect_set(source_row_id) AS source_row_ids
            FROM a GROUP BY {cols}),
          ranked AS (
            SELECT *, dense_rank() OVER (PARTITION BY {k} ORDER BY CAST(version AS INT) DESC) AS rk
            FROM payloads WHERE try_cast(version AS INT) > 0)
          SELECT {cols}, source_row_ids, count(*) OVER (PARTITION BY {k}) > 1 AS is_conflict
          FROM ranked WHERE rk = 1"""

    # 1. Disponível no cutoff, replays e versões
    view("pe", latest("processor_events", ["processor_system", "event_id"]))
    view("rf", latest("refund_events", ["processor_system", "refund_id"]))
    view("st", latest("settlement_lines", ["provider_system", "posting_id"]))
    view("mp", latest("reference_mappings", ["mapping_system", "mapping_id"]))
    view("bad_ts", f"""
      SELECT s.processor_system, s.processor_reference, collect_set(s.source_row_id) AS source_row_ids
      FROM {T('processor_events')} s
      JOIN {T('delivery_manifests')} m
        ON m.source_table = 'processor_events' AND m.delivery_id = s.delivery_id
      WHERE try_cast(m.delivered_at AS TIMESTAMP) <= TIMESTAMP '{ts}'
        AND s.event_type = 'CAPTURE'
        AND s.part_date IS NULL
        AND try_cast(s.effective_at AS TIMESTAMP) IS NULL
      GROUP BY s.processor_system, s.processor_reference""")

    # 2. Pagamentos, dia e banco
    view("gw", f"""
      SELECT gateway_system, gateway_reference, terminal_system, terminal_id, currency_cd,
             CAST(request_timestamp AS TIMESTAMP) AS request_ts,
             collect_set(source_row_id) AS source_row_ids
      FROM ({available('gateway_requests', 'request_timestamp', w0, d)})
      GROUP BY gateway_system, gateway_reference, terminal_system, terminal_id, currency_cd,
               CAST(request_timestamp AS TIMESTAMP)""")
    view("payments", f"""
      SELECT g.gateway_system, g.gateway_reference, g.currency_cd AS request_currency,
             to_date(g.request_ts) AS payment_day, t.acquiring_bank_id, g.source_row_ids
      FROM {V('gw')} g
      LEFT JOIN ({available('terminal_assignments', 'valid_from')}) t
        ON t.terminal_system = g.terminal_system AND t.terminal_id = g.terminal_id
       AND g.request_ts >= CAST(t.valid_from AS TIMESTAMP)
       AND g.request_ts <  CAST(t.valid_to AS TIMESTAMP)
      WHERE to_date(g.request_ts) BETWEEN DATE '{w0}' AND DATE '{d}'""")

    # 3. Mappings com destino único
    view("links", f"""
      SELECT from_system, from_reference,
             min(gateway_system) AS gateway_system, min(gateway_reference) AS gateway_reference
      FROM {V('mp')} WHERE NOT is_conflict
      GROUP BY from_system, from_reference
      HAVING count(DISTINCT gateway_system, gateway_reference) = 1""")
    view("bad_gw", f"""
      SELECT l.gateway_system, l.gateway_reference, flatten(collect_list(b.source_row_ids)) AS row_ids
      FROM {V('bad_ts')} b JOIN {V('links')} l
        ON l.from_system = b.processor_system AND l.from_reference = b.processor_reference
      GROUP BY l.gateway_system, l.gateway_reference""")

    # 4. Esperado
    view("expected", f"""
      WITH caps AS (SELECT * FROM {V('pe')} WHERE event_type = 'CAPTURE'),
      cap_ids AS (
        SELECT processor_system, event_id,
               bool_or(is_conflict OR try_cast(amount_minor AS BIGINT) IS NULL) AS unusable
        FROM caps GROUP BY processor_system, event_id),
      revs AS (
        SELECT r.*, c.event_id IS NULL AS parent_missing, coalesce(c.unusable, false) AS parent_unusable
        FROM {V('pe')} r
        LEFT JOIN cap_ids c ON c.processor_system = r.processor_system AND c.event_id = r.related_event_id
        WHERE r.event_type = 'REVERSAL'),
      refunds AS (
        SELECT f.*, c.event_id IS NULL AS parent_missing, coalesce(c.unusable, false) AS parent_unusable
        FROM {V('rf')} f
        LEFT JOIN cap_ids c ON c.processor_system = f.processor_system AND c.event_id = f.capture_event_id
        WHERE f.refund_status = 'COMPLETED'),
      moves AS (
        SELECT processor_system, processor_reference, currency_cd,
               CASE WHEN is_conflict THEN 0 ELSE coalesce(try_cast(amount_minor AS BIGINT), 0) END AS amount,
               CASE WHEN is_conflict THEN 'CAPTURE_VERSION_CONFLICT'
                    WHEN try_cast(amount_minor AS BIGINT) IS NULL THEN 'CAPTURE_AMOUNT_INVALID' END AS reason,
               CAST(settlement_due_at AS TIMESTAMP) AS due, source_row_ids
        FROM caps
        UNION ALL
        SELECT processor_system, processor_reference, currency_cd,
               CASE WHEN is_conflict OR parent_missing THEN 0 ELSE -try_cast(amount_minor AS BIGINT) END,
               CASE WHEN is_conflict THEN 'REVERSAL_VERSION_CONFLICT'
                    WHEN parent_missing THEN 'REVERSAL_CAPTURE_NOT_ELIGIBLE'
                    WHEN parent_unusable THEN 'REVERSAL_CAPTURE_UNUSABLE' END,
               CAST(NULL AS TIMESTAMP), source_row_ids
        FROM revs
        UNION ALL
        SELECT processor_system, processor_reference, currency_cd,
               CASE WHEN is_conflict OR parent_missing THEN 0 ELSE -try_cast(amount_minor AS BIGINT) END,
               CASE WHEN is_conflict THEN 'REFUND_VERSION_CONFLICT'
                    WHEN parent_missing THEN 'REFUND_CAPTURE_NOT_ELIGIBLE'
                    WHEN parent_unusable THEN 'REFUND_CAPTURE_UNUSABLE' END,
               CAST(NULL AS TIMESTAMP), source_row_ids
        FROM refunds)
      SELECT l.gateway_system, l.gateway_reference, m.currency_cd,
             sum(m.amount) AS expected_amount_minor,
             max(m.due) AS settlement_due_at,
             array_distinct(collect_list(m.reason)) AS reasons,
             flatten(collect_list(m.source_row_ids)) AS row_ids
      FROM moves m
      JOIN {V('links')} l ON l.from_system = m.processor_system AND l.from_reference = m.processor_reference
      GROUP BY l.gateway_system, l.gateway_reference, m.currency_cd""")

    # 5. Liquidado e não ligado
    view("settled", f"""
      SELECT l.gateway_system, l.gateway_reference, s.currency_cd,
             sum(CASE WHEN s.is_conflict THEN 0 ELSE CAST(s.signed_amount_minor AS BIGINT) END)
               AS settled_amount_minor,
             array_distinct(collect_list(CASE WHEN s.is_conflict THEN 'SETTLEMENT_VERSION_CONFLICT' END))
               AS reasons,
             flatten(collect_list(s.source_row_ids)) AS row_ids
      FROM {V('st')} s
      JOIN {V('links')} l ON l.from_system = s.provider_system AND l.from_reference = s.provider_reference
      GROUP BY l.gateway_system, l.gateway_reference, s.currency_cd""")
    view("unlinked", f"""
      SELECT s.provider_system, s.provider_reference, s.currency_cd,
             CAST(s.booking_date AS DATE) AS payment_day,
             coalesce(nullif(trim(s.bank_id), ''), 'UNKNOWN') AS acquiring_bank_id,
             sum(CAST(s.signed_amount_minor AS BIGINT)) AS settled_amount_minor,
             flatten(collect_list(s.source_row_ids)) AS row_ids
      FROM {V('st')} s
      LEFT ANTI JOIN {V('links')} l
        ON l.from_system = s.provider_system AND l.from_reference = s.provider_reference
      WHERE CAST(s.booking_date AS DATE) BETWEEN DATE '{w0}' AND DATE '{d}'
      GROUP BY s.provider_system, s.provider_reference, s.currency_cd,
               CAST(s.booking_date AS DATE), coalesce(nullif(trim(s.bank_id), ''), 'UNKNOWN')""")

    # 6. Reconciliação e estado
    return spark.sql(f"""
      WITH money AS (
        SELECT coalesce(e.gateway_system, s.gateway_system) AS gateway_system,
               coalesce(e.gateway_reference, s.gateway_reference) AS gateway_reference,
               coalesce(e.currency_cd, s.currency_cd) AS currency_cd,
               coalesce(e.expected_amount_minor, 0) AS expected_amount_minor,
               coalesce(s.settled_amount_minor, 0) AS settled_amount_minor,
               e.settlement_due_at,
               concat(coalesce(e.reasons, array()), coalesce(s.reasons, array())) AS reasons,
               concat(coalesce(e.row_ids, array()), coalesce(s.row_ids, array())) AS row_ids
        FROM {V('expected')} e
        FULL OUTER JOIN {V('settled')} s
          ON e.gateway_system = s.gateway_system AND e.gateway_reference = s.gateway_reference
         AND e.currency_cd = s.currency_cd),
      linked AS (
        SELECT concat(p.gateway_system, '|', p.gateway_reference) AS payment_key,
               coalesce(m.currency_cd, p.request_currency) AS currency_cd,
               p.payment_day,
               coalesce(p.acquiring_bank_id, 'UNKNOWN') AS acquiring_bank_id,
               coalesce(m.expected_amount_minor, 0) AS expected_amount_minor,
               coalesce(m.settled_amount_minor, 0) AS settled_amount_minor,
               m.settlement_due_at,
               concat(coalesce(m.reasons, array()),
                      CASE WHEN b.gateway_reference IS NOT NULL
                           THEN array('CAPTURE_INVALID_EFFECTIVE_AT') ELSE array() END) AS dq_reasons,
               false AS is_unlinked,
               concat(p.source_row_ids, coalesce(m.row_ids, array()), coalesce(b.row_ids, array()))
                 AS source_row_ids
        FROM {V('payments')} p
        LEFT JOIN money m
          ON m.gateway_system = p.gateway_system AND m.gateway_reference = p.gateway_reference
        LEFT JOIN {V('bad_gw')} b
          ON b.gateway_system = p.gateway_system AND b.gateway_reference = p.gateway_reference
        WHERE m.gateway_reference IS NOT NULL OR b.gateway_reference IS NOT NULL),
      unl AS (
        SELECT concat(provider_system, '|', provider_reference) AS payment_key, currency_cd,
               payment_day, acquiring_bank_id,
               CAST(0 AS BIGINT) AS expected_amount_minor, settled_amount_minor,
               CAST(NULL AS TIMESTAMP) AS settlement_due_at,
               CAST(array() AS ARRAY<STRING>) AS dq_reasons, true AS is_unlinked, row_ids AS source_row_ids
        FROM {V('unlinked')}),
      allrows AS (SELECT * FROM linked UNION ALL SELECT * FROM unl)
      SELECT '{cut_name}' AS cutoff_name, TIMESTAMP '{ts}' AS cutoff_ts,
             payment_key, currency_cd, payment_day, acquiring_bank_id,
             expected_amount_minor, settled_amount_minor,
             expected_amount_minor - settled_amount_minor AS outstanding_amount_minor,
             settlement_due_at,
             CASE WHEN is_unlinked THEN 'UNLINKED'
                  WHEN expected_amount_minor = settled_amount_minor THEN 'MATCHED'
                  WHEN expected_amount_minor < settled_amount_minor THEN 'OVERSETTLED'
                  WHEN TIMESTAMP '{ts}' < settlement_due_at THEN 'PENDING'
                  ELSE 'OVERDUE' END AS status,
             size(array_distinct(dq_reasons)) > 0 AS dq_issue,
             array_sort(array_distinct(dq_reasons)) AS dq_reasons,
             array_sort(array_distinct(source_row_ids)) AS source_row_ids
      FROM allrows""")


def daily_close_final(recon_view, day):
    """Q2 (daily_close) + Q3 (blocking_case_count e sign_off_decision) para um dia."""
    return spark.sql(f"""
      SELECT cutoff_name, payment_day, acquiring_bank_id AS bank_id, currency_cd,
             sum(expected_amount_minor) AS expected_total_minor,
             sum(settled_amount_minor) AS settled_total_minor,
             sum(outstanding_amount_minor) AS outstanding_total_minor,
             count(*) AS n_rows,
             count_if(status = 'MATCHED' AND NOT dq_issue) AS n_matched,
             count_if(status = 'PENDING' AND NOT dq_issue) AS n_pending,
             count_if(status = 'OVERDUE' AND NOT dq_issue) AS n_overdue,
             count_if(status = 'OVERSETTLED' AND NOT dq_issue) AS n_oversettled,
             count_if(status = 'UNLINKED' AND NOT dq_issue) AS n_unlinked,
             count_if(dq_issue) AS n_dq_issue,
             -- Q3: linha com dq_issue = um caso por motivo; senão um caso com o estado; PENDING não bloqueia
             sum(CASE WHEN dq_issue THEN size(dq_reasons)
                      WHEN status IN ('OVERDUE', 'OVERSETTLED', 'UNLINKED') THEN 1 ELSE 0 END)
               AS blocking_case_count
      FROM {recon_view}
      WHERE payment_day = DATE '{day}'
      GROUP BY cutoff_name, payment_day, acquiring_bank_id, currency_cd""").withColumn(
        "sign_off_decision", F.when(F.col("blocking_case_count") > 0, "HOLD").otherwise("SIGN_OFF"))


def trace(recon_view, w0, d):
    """Q3.3: casos não resolvidos por dia de pagamento (uma linha por dia)."""
    return spark.sql(f"""
      WITH cases AS (
        SELECT payment_day, CASE WHEN dq_issue THEN dq_reasons ELSE array(status) END AS reasons
        FROM {recon_view}
        WHERE payment_day BETWEEN DATE '{w0}' AND DATE '{d}'
          AND (dq_issue OR status IN ('PENDING', 'OVERDUE', 'OVERSETTLED', 'UNLINKED')))
      SELECT payment_day,
             count_if(reason <> 'PENDING')   AS blocking_cases,
             count_if(reason = 'PENDING')    AS pending_cases,
             count_if(reason = 'OVERDUE')    AS overdue,
             count_if(reason = 'OVERSETTLED') AS oversettled,
             count_if(reason = 'UNLINKED')   AS unlinked,
             count_if(reason NOT IN ('OVERDUE', 'OVERSETTLED', 'UNLINKED', 'PENDING')) AS data_quality
      FROM cases LATERAL VIEW explode(reasons) r AS reason
      GROUP BY payment_day""")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 3. Correção primeiro: os três layouts dão o resultado das tabelas do grupo?
# MAGIC
# MAGIC Referência: `<tag>_daily_close_final` (Q3) e `<tag>_reconciliation` (Q2) para D a C2. Foram calculadas pelo
# MAGIC pipeline do grupo a partir das tabelas bronze, **sem** os predicados de data. Se os três layouts derem
# MAGIC exatamente as mesmas linhas, os predicados não mudaram o resultado.
# MAGIC Compara-se linha a linha, não só totais: totais iguais podem esconder valores trocados (P3).

# COMMAND ----------

LAYOUTS = ["csv", "plain", "by_date"]
CLOSE_COLS = ["cutoff_name", "payment_day", "bank_id", "currency_cd", "expected_total_minor",
              "settled_total_minor", "outstanding_total_minor", "n_rows", "n_matched", "n_pending",
              "n_overdue", "n_oversettled", "n_unlinked", "n_dq_issue", "blocking_case_count",
              "sign_off_decision"]
RECON_COLS = ["payment_key", "currency_cd", "payment_day", "acquiring_bank_id", "expected_amount_minor",
              "settled_amount_minor", "outstanding_amount_minor", "status", "dq_issue", "dq_reasons"]

def rows_of(df, cols):
    return sorted(tuple(r) for r in df.select(*cols).collect())

ref_close = rows_of(spark.table(f"{SCHEMA}.{TAG}_daily_close_final")
                    .where(f"cutoff_name = '{CUTOFF}' AND payment_day = DATE '{D}'"), CLOSE_COLS)
ref_recon = (spark.table(f"{SCHEMA}.{TAG}_reconciliation")
             .where(f"cutoff_name = '{CUTOFF}' AND payment_day = DATE '{D}'").select(*RECON_COLS))
print("Referência (daily_close_final, D, C2):", len(ref_close), "closes")

for layout in LAYOUTS:
    register_layout(layout)
    recon = build_recon(layout, D, D, CUTOFF)
    recon.createOrReplaceTempView(f"q4_{layout}_recon")
    got = rows_of(daily_close_final(f"q4_{layout}_recon", D), CLOSE_COLS)
    mine = recon.where(f"payment_day = DATE '{D}'").select(*RECON_COLS)
    extra, missing = mine.exceptAll(ref_recon).count(), ref_recon.exceptAll(mine).count()
    print(f"{layout:8s} close igual: {got == ref_close} | linhas de pagamento a mais: {extra}, em falta: {missing}")
    assert got == ref_close, f"{layout}: daily close diferente da referência"
    assert extra == 0 and missing == 0, f"{layout}: reconciliação diferente da referência"

display(daily_close_final("q4_by_date_recon", D).orderBy("bank_id", "currency_cd"))

# COMMAND ----------

# MAGIC %md
# MAGIC Este é o resultado mais importante até agora: os três formatos dão exatamente o mesmo close que a tua colega calculou, e o pagamento a pagamento bate também.
# MAGIC
# MAGIC O que isto prova
# MAGIC
# MAGIC 1. A comparação de velocidade passa a ser válida. O enunciado exige "verify equivalent logical results". Está provado: nos três formatos, as 9 linhas do close (totais, contagens, casos bloqueantes e decisão) são iguais às da full_daily_close_final.
# MAGIC
# MAGIC 2. A prova foi feita ao nível de cada pagamento, não só dos totais. As colunas "a mais: 0, em falta: 0" comparam cada linha da reconciliação: chave, banco, valores, estado e motivos de dados. É a lição do P3: totais iguais podem esconder erros, como valores trocados entre canais que somam o mesmo. Aqui não há nada escondido.
# MAGIC
# MAGIC 3. A hipótese dos filtros de datas foi confirmada na full release. Lembras-te do pressuposto de que um movimento nunca é efetivo antes do dia do pagamento? Só o tínhamos verificado no extrato de desenvolvimento. O resultado by_date: True | 0 | 0 mostra que os filtros não deitaram fora nada que importasse, também na release completa. Os colegas calcularam a referência sem filtros; nós calculámos com filtros, e o resultado é igual. Isto inclui as capturas com data inválida: se a pasta delas se tivesse perdido, os casos CAPTURE_INVALID_EFFECTIVE_AT não bateriam certo.
# MAGIC
# MAGIC Na tabela: o BANK05/EUR tem expected = settled = 86 692 986, ou seja, €866 929,86 sem nada em falta. É o único close com SIGN_OFF.
# MAGIC
# MAGIC Para o relatório, uma frase possível:
# MAGIC
# MAGIC "Before timing, each layout's daily close for D at C2 was compared with the group's daily_close_final (9 closes) and its payment-level reconciliation (row-by-row, both directions). All three layouts matched exactly, which also validates the date predicates used for partition pruning."

# COMMAND ----------

# MAGIC %md
# MAGIC ## 4. W1 — benchmark do daily close de D a C2
# MAGIC
# MAGIC Uma execução cronometrada = registar o layout + construir a query + `collect()` das linhas do close.
# MAGIC Primeiro um warm-up por layout (não contado), depois 3 rotações: `csv, plain, by_date` → `plain, by_date, csv`
# MAGIC → `by_date, csv, plain`. A rotação evita que um layout beneficie sempre da mesma posição (P3, P4).
# MAGIC Cada resultado é comparado com a referência **depois** de parar o cronómetro.
# MAGIC A hora UTC impressa serve para encontrar a execução no Query History (secção 6).

# COMMAND ----------

def run_w1(layout):
    register_layout(layout)
    recon = build_recon(layout, D, D, CUTOFF)
    recon.createOrReplaceTempView(f"q4_{layout}_recon")
    return daily_close_final(f"q4_{layout}_recon", D).select(*CLOSE_COLS).collect()

def timed(fn, *args):
    t0 = perf_counter()
    out = fn(*args)
    return perf_counter() - t0, out

W1_ROUNDS = 3
w1_warm, w1_times, run_log = {}, {l: [] for l in LAYOUTS}, []

for layout in LAYOUTS:                                   # warm-up
    s, out = timed(run_w1, layout)
    assert sorted(tuple(r) for r in out) == ref_close, layout
    w1_warm[layout] = s
    print(f"warm-up {layout:8s} {s:7.2f} s")

for rot in range(W1_ROUNDS):                             # execuções medidas, ordem rodada
    order = LAYOUTS[rot:] + LAYOUTS[:rot]
    for pos, layout in enumerate(order, 1):
        started = datetime.now(timezone.utc).strftime("%H:%M:%S")
        s, out = timed(run_w1, layout)
        assert sorted(tuple(r) for r in out) == ref_close, layout      # fora do cronómetro
        w1_times[layout].append(s)
        run_log.append(("W1", layout, rot + 1, pos, started, s))
        print(f"{started} UTC  ronda {rot + 1} pos {pos}  {layout:8s} {s:7.2f} s")

# COMMAND ----------

# MAGIC %md
# MAGIC Este resultado é inesperado, e por isso mesmo muito interessante para a tua Q4.
# MAGIC
# MAGIC Os números
# MAGIC |Formato|Ronda 1|Ronda 2|Ronda 3|Mediana|Intervalo|
# MAGIC |---|---|---|---|---|---|
# MAGIC |CSV|	25,78|24,65|	24,25|	24,65 s|	|24,25 – 25,78|
# MAGIC |Parquet simples|	17,57|	17,46|	17,06|	17,46 s|	17,06 – 17,57|
# MAGIC |Parquet por data|	27,60|	26,38|	25,84|	26,38 s	|25,84 – 27,60|
# MAGIC
# MAGIC - Parquet simples: 24,65 / 17,46 = 1,41× mais rápido do que o CSV. Ganhou nas 3 rondas.
# MAGIC - Parquet por data: o mais lento dos três. Perdeu para o simples nas 3 rondas e foi ligeiramente mais lento do que o CSV.
# MAGIC - As medições são estáveis. Cada formato varia menos de 1,5 s entre rondas, e os intervalos não se sobrepõem. Não é ruído: as diferenças são reais.
# MAGIC
# MAGIC Porque é que isto é surpreendente:
# MAGIC
# MAGIC O inventário dizia que o formato por data só precisava de ler 73 MB, contra 459 MB do Parquet simples. Seria de esperar que fosse o mais rápido. Há duas pistas nos números.
# MAGIC
# MAGIC Pista 1: ler menos bytes ajuda pouco neste close. O Parquet simples lê 5,7× menos bytes do que o CSV, mas só é 1,4× mais rápido. Se o tempo dependesse sobretudo da leitura, a diferença seria muito maior. Isto sugere que a maior parte dos ~17 s é gasta noutras coisas:
# MAGIC - o processamento: os joins, os agrupamentos e a ordenação das versões (dense_rank), que obrigam a shuffles (trocas de dados entre computadores);
# MAGIC - os custos fixos de cada execução (planear, lançar tarefas).
# MAGIC
# MAGIC O formato não muda nada disto.
# MAGIC
# MAGIC Pista 2: o formato por data tem custos que os outros não têm. As hipóteses mais prováveis são:
# MAGIC
# MAGIC 1. Descobrir as pastas. Para ler um diretório particionado, o Spark tem primeiro de listar todas as pastas e ficheiros (162, contra 43) para saber que partições existem. Os Volumes ficam em armazenamento na cloud, onde listar é lento. E o nosso cronómetro inclui este passo em cada execução.
# MAGIC 2. Muitos ficheiros pequenos. Cada ficheiro tem em média 2,7 MB. Cada um tem um custo fixo para ser aberto, e pode gerar mais tarefas pequenas.
# MAGIC 3. O pruning pode não ter funcionado como esperávamos. Se o Spark não aplicou os filtros às pastas, leu os 437 MB mais o custo das pastas. É possível, por causa das vistas e dos joins encadeados.
# MAGIC
# MAGIC Ainda não sabemos qual destas é a verdadeira. Para o relatório não podemos adivinhar: temos de confirmar com evidência. A ferramenta para isso é o Query Profile (Secção 6).
# MAGIC
# MAGIC E isto é bom para a nota. O critério de avaliação diz "explanation of the observed bottleneck". Um resultado que contraria a expectativa, explicado com evidência, vale mais do que um resultado óbvio. É exatamente a lição do TP3: "medir antes de otimizar; o gargalo pode não estar onde pensamos."

# COMMAND ----------

INPUT_ROWS = inv.where("layout = 'CSV'").agg(F.sum("rows")).first()[0]   # linhas lógicas das 7 fontes
base = median(w1_times["csv"])
print(f"{'layout':10s} {'mediana s':>10s} {'min-max s':>14s} {'speedup vs CSV':>15s} {'linhas/s':>12s}")
for layout in LAYOUTS:
    t = w1_times[layout]
    print(f"{layout:10s} {median(t):10.2f} {min(t):6.2f}-{max(t):6.2f} {base / median(t):14.2f}x "
          f"{INPUT_ROWS / median(t):12,.0f}")

# Quantas vezes o by_date ganhou ao plain na mesma ronda?
wins = sum(b < p for b, p in zip(w1_times["by_date"], w1_times["plain"]))
print(f"by_date mais rápido que plain em {wins} de {W1_ROUNDS} rondas")

# COMMAND ----------

# MAGIC %md
# MAGIC O que o código seguinte faz: 
# MAGIC é o mesmo close das rondas anteriores, mas com três marcas de tempo em vez de duas:
# MAGIC - de t0 a t1: a preparação, que inclui criar as vistas, descobrir os ficheiros e construir a consulta;
# MAGIC - de t1 a t2: o cálculo, ou seja, o collect(), a ação.
# MAGIC
# MAGIC Tem também um aquecimento e 3 rondas em ordem rodada, e a verificação fica fora do tempo. Os tempos são guardados no run_log, para irem para a tabela final da Secção 7.
# MAGIC
# MAGIC O que esperar (mais ou menos o que deduzimos a partir do Query History): preparação de ~10 s no CSV e no plain e de ~21 s no by_date; cálculo de ~14,6 s, ~8 s e ~5,5 s, respetivamente. Demora uns 6 minutos.
# MAGIC

# COMMAND ----------

# 4.1 Decomposição de cada execução: preparação (criar vistas, descobrir ficheiros) vs cálculo (collect)
def run_w1_split(layout):
    t0 = perf_counter()
    register_layout(layout)                                    # vistas das 7 fontes
    recon = build_recon(layout, D, D, CUTOFF)                  # vistas intermédias do close
    recon.createOrReplaceTempView(f"q4_{layout}_recon")
    query = daily_close_final(f"q4_{layout}_recon", D).select(*CLOSE_COLS)
    t1 = perf_counter()                                        # fim da preparação
    out = query.collect()                                      # a ação: cálculo do close
    t2 = perf_counter()                                        # fim do cálculo
    return t1 - t0, t2 - t1, out

split = {l: {"setup": [], "exec": []} for l in LAYOUTS}

for layout in LAYOUTS:                                         # warm-up (não contado)
    run_w1_split(layout)

for rot in range(W1_ROUNDS):                                   # 3 rondas, ordem rodada
    order = LAYOUTS[rot:] + LAYOUTS[:rot]
    for pos, layout in enumerate(order, 1):
        started = datetime.now(timezone.utc).strftime("%H:%M:%S")
        s, e, out = run_w1_split(layout)
        assert sorted(tuple(r) for r in out) == ref_close, layout   # verificação fora do tempo
        split[layout]["setup"].append(s)
        split[layout]["exec"].append(e)
        run_log.append(("W1 setup", layout, rot + 1, pos, started, s))
        run_log.append(("W1 exec", layout, rot + 1, pos, started, e))
        print(f"{started} UTC  ronda {rot + 1} pos {pos}  {layout:8s} preparação {s:6.2f} s | cálculo {e:6.2f} s")

print(f"\n{'layout':10s} {'preparação (med)':>17s} {'cálculo (med)':>14s} {'total':>8s}")
for layout in LAYOUTS:
    ms, me = median(split[layout]["setup"]), median(split[layout]["exec"])
    print(f"{layout:10s} {ms:17.2f} {me:14.2f} {ms + me:8.2f}")

# COMMAND ----------

# MAGIC %md
# MAGIC Decomposição do workload 1:
# MAGIC
# MAGIC |Formato|	Preparação|	Cálculo	|Total|
# MAGIC |---|---|---|---|
# MAGIC |CSV	|10,45 s|	15,92 s|	26,37 s|
# MAGIC |Parquet simples	|9,02 s|	8,29 s|	17,31 s (winner)| 
# MAGIC |Parquet por data|	21,06 s|	6,00 s (winner)|	27,06 s|
# MAGIC
# MAGIC Isto confirma, agora medido no próprio notebook, o que tínhamos deduzido do Query History:
# MAGIC
# MAGIC - no cálculo, o Parquet por data é o mais rápido: 2,65× mais rápido do que o CSV e 1,38× mais rápido do que o simples;
# MAGIC - na preparação, o Parquet por data gasta mais ~12 s, a descobrir as partições;
# MAGIC - de ponta a ponta, ganha o Parquet simples.
# MAGIC
# MAGIC Repara que reparaste também o Run all above da Secção 4: as medianas totais desta sessão (26,15 / 18,70 / 28,57 s) são um pouco mais altas do que as da madrugada (24,65 / 17,46 / 26,38 s), cerca de 5–8%, mas a ordem é a mesma. Isto é bom para o relatório: mostra que a conclusão é estável entre sessões, mesmo que os segundos exatos variem. Usamos os números desta sessão, que foram os que ficaram gravados na tabela q4_full_timings.

# COMMAND ----------

# MAGIC %md
# MAGIC ## 5. W2 — trace de 7 dias dos casos não resolvidos a C2
# MAGIC
# MAGIC | Desenho | O que faz cada pedido de trace |
# MAGIC | --- | --- |
# MAGIC | **Baseline: recalcular** | Corre o close inteiro da janela 25–31/01 a partir das fontes (layout escolhido no W1) e depois conta os casos |
# MAGIC | **Melhorado: snapshot materializado** | Lê um snapshot da reconciliação a C2 já gravado (Delta, particionado por `payment_day`) e conta os casos |
# MAGIC
# MAGIC O snapshot paga-se **uma vez**: o tempo de o escrever regista-se à parte. É o mesmo princípio do pipeline do grupo,
# MAGIC que guarda a reconciliação e a fila. Trade-off: cada trace fica barato, mas há mais armazenamento e um passo de
# MAGIC escrita. A resposta só é tão recente quanto o snapshot, por isso uma entrega posterior obriga a reescrevê-lo.
# MAGIC Referência: `<tag>_exception_queue` da Q3 (C2), agrupada da mesma forma.

# COMMAND ----------

W2_LAYOUT = "plain"       # trocar pelo layout mais rápido no W1, se for outro
TRACE_COLS = ["payment_day", "blocking_cases", "pending_cases", "overdue", "oversettled", "unlinked", "data_quality"]
SNAP = f"{SCHEMA}.q4_{TAG}_recon_c2_snapshot"

ref_trace = rows_of(spark.sql(f"""
  SELECT payment_day,
         count_if(is_blocking) AS blocking_cases, count_if(NOT is_blocking) AS pending_cases,
         count_if(reason = 'OVERDUE') AS overdue, count_if(reason = 'OVERSETTLED') AS oversettled,
         count_if(reason = 'UNLINKED') AS unlinked,
         count_if(reason NOT IN ('OVERDUE','OVERSETTLED','UNLINKED','PENDING')) AS data_quality
  FROM {SCHEMA}.{TAG}_exception_queue
  WHERE cutoff_name = '{CUTOFF}' AND payment_day BETWEEN DATE '{W0}' AND DATE '{D}'
  GROUP BY payment_day"""), TRACE_COLS)

def run_w2_baseline():
    register_layout(W2_LAYOUT)
    build_recon(W2_LAYOUT, W0, D, CUTOFF).createOrReplaceTempView("q4_w2_recon")
    return trace("q4_w2_recon", W0, D).select(*TRACE_COLS).collect()

def run_w2_snapshot():
    (spark.table(SNAP).where(f"payment_day BETWEEN DATE '{W0}' AND DATE '{D}'")
     .createOrReplaceTempView("q4_w2_snap"))
    return trace("q4_w2_snap", W0, D).select(*TRACE_COLS).collect()

# Custo único de materializar o snapshot (fora das execuções medidas do trace)
register_layout(W2_LAYOUT)
t0 = perf_counter()
(build_recon(W2_LAYOUT, W0, D, CUTOFF).write.format("delta").mode("overwrite")
 .option("overwriteSchema", "true").partitionBy("payment_day").saveAsTable(SNAP))
materialize_s = perf_counter() - t0
print(f"Escrita única do snapshot: {materialize_s:.1f} s")

W2 = {"baseline": run_w2_baseline, "snapshot": run_w2_snapshot}
w2_times = {k: [] for k in W2}
for name, fn in W2.items():                              # warm-up + verificação
    s, out = timed(fn)
    assert sorted(tuple(r) for r in out) == ref_trace, name
    print(f"warm-up {name:9s} {s:7.2f} s")

for rnd, order in enumerate([("baseline", "snapshot"), ("snapshot", "baseline"), ("baseline", "snapshot")], 1):
    for pos, name in enumerate(order, 1):
        started = datetime.now(timezone.utc).strftime("%H:%M:%S")
        s, out = timed(W2[name])
        assert sorted(tuple(r) for r in out) == ref_trace, name
        w2_times[name].append(s)
        run_log.append(("W2", name, rnd, pos, started, s))
        print(f"{started} UTC  ronda {rnd} pos {pos}  {name:9s} {s:7.2f} s")

mb, ms = median(w2_times["baseline"]), median(w2_times["snapshot"])
print(f"baseline {mb:.2f} s | snapshot {ms:.2f} s | speedup {mb / ms:.1f}x")
if mb > ms:
    print(f"O snapshot compensa a partir de {materialize_s / (mb - ms):.1f} pedidos de trace")
display(spark.createDataFrame(ref_trace, TRACE_COLS).orderBy("payment_day"))

# COMMAND ----------

# MAGIC %md
# MAGIC Workload 2: recalcular contra snapshot
# MAGIC
# MAGIC |Desenho|	Mediana|	Intervalo|
# MAGIC |---|---|---|
# MAGIC |Baseline: recalcular a semana a partir do Parquet simples|	21,37 s	|20,85 – 21,93|
# MAGIC |Melhorado: ler o snapshot guardado	|0,94 s	|0,81 – 1,03|
# MAGIC
# MAGIC - 22,8× mais rápido. Os intervalos ficam muito longe um do outro, por isso não há dúvida nenhuma.
# MAGIC - O resultado está certo. A tabela por dia é exatamente igual à da Q3 (12 728, 13 389, … 31 115, total 110 529, 0 PENDING), e todas as execuções passaram a verificação.
# MAGIC - O trade-off: escrever o snapshot custou 27,2 s, uma vez. Cada trace poupa ~20 s, por isso o snapshot compensa logo a partir do 2.º pedido de trace (o notebook calculou 1,3). Em contrapartida, ocupa espaço e só está tão atualizado quanto a última vez que foi escrito: uma entrega nova de dados obriga a reescrevê-lo.
# MAGIC
# MAGIC Há ainda um pormenor interessante para a discussão: recalcular 7 dias (21,4 s) custa pouco mais do que recalcular 1 dia (18,7 s). Há duas razões:
# MAGIC - o close lê sempre todos os movimentos até ao cutoff, seja qual for o tamanho da janela;
# MAGIC - há ~9 s de preparação fixa.
# MAGIC
# MAGIC O trabalho extra dos 6 dias a mais é só uma parte pequena do total.

# COMMAND ----------

# MAGIC %md
# MAGIC ## 6. Evidência do scan (Query Profile)
# MAGIC
# MAGIC Para uma execução medida de cada layout (usar a hora UTC impressa):
# MAGIC **Query History** (barra lateral) → abrir a query → **Query profile** → nós de scan das tabelas grandes →
# MAGIC copiar *files read*, *files pruned* e *bytes read*. Se a execução usou cache, anotar.

# COMMAND ----------

profile = {l: {"files_read": "N/A", "files_pruned": "N/A", "bytes_read": "N/A"} for l in LAYOUTS}
# profile["by_date"] = {"files_read": "...", "files_pruned": "...", "bytes_read": "..."}

# Custo fixo de uma ação quase vazia: mostra quanto do tempo não depende do volume de dados (P3)
timed(lambda: spark.range(1).count())
floor = median(timed(lambda: spark.range(1).count())[0] for _ in range(5))
print(f"Ação trivial do Spark: {floor:.2f} s")

# COMMAND ----------

# MAGIC %md
# MAGIC Ação trivial: 0,24 s
# MAGIC
# MAGIC É o custo de um pedido praticamente vazio ao Spark. A preparação do close faz ~23 pedidos (as vistas), e cada um tem este tipo de custo fixo, mais a descoberta de ficheiros. Isto ajuda a explicar porque é que a preparação pesa tanto.

# COMMAND ----------

# MAGIC %md ## 7. Tabela de resultados (para o relatório e para `docs/evidence`)

# COMMAND ----------

summary = spark.createDataFrame(
    [("W1 daily close D@C2", l, len(w1_times[l]), median(w1_times[l]), min(w1_times[l]), max(w1_times[l]),
      w1_warm[l]) for l in LAYOUTS] +
    [("W2 trace 7 dias @C2", k, len(w2_times[k]), median(w2_times[k]), min(w2_times[k]), max(w2_times[k]), None)
     for k in w2_times],
    "workload string, configuration string, timed_runs int, median_s double, min_s double, max_s double, "
    "warmup_s double")
display(summary)

runs = spark.createDataFrame(run_log, "workload string, configuration string, round int, position int, "
                                     "started_utc string, seconds double")
(runs.withColumn("run_started", F.lit(ENV["started_utc"]))
 .write.mode("append").saveAsTable(f"{SCHEMA}.q4_{TAG}_timings"))
display(runs)
print(ENV, "| snapshot write s:", round(materialize_s, 1))