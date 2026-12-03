"""ETL — Dados Abertos do CNPJ (Receita Federal).

Uso:
  python -m app.etl.receita --fonte /dados/cnpj/2026-11 --referencia 2026-11
  python -m app.etl.receita --fonte https://arquivos.receitafederal.gov.br/dados/cnpj/dados_abertos_cnpj/2026-11/ --referencia 2026-11

--fonte aceita uma pasta local com os .zip oficiais ou a URL da pasta mensal publicada pela RF
(página oficial: https://dados.gov.br/dados/conjuntos-dados/cadastro-nacional-da-pessoa-juridica---cnpj).

Etapas: validação dos arquivos (zip íntegro, sha256, layout de colunas) → COPY para staging → normalização →
deduplicação → upsert (atualização incremental por chave) → georreferenciamento aproximado pelo município →
registro de versão/auditoria em ref.dataset_versions.

Minimização (LGPD): o CPF (já mascarado pela RF) e os dados de representante legal NÃO são carregados.
"""
import argparse
import csv
import hashlib
import io
import os
import re
import sys
import time
import zipfile
from datetime import date
from pathlib import Path

import httpx
import psycopg
from psycopg.types.json import Jsonb

csv.field_size_limit(10_000_000)

LAYOUTS = {
    "empresas": 7, "estabelecimentos": 30, "socios": 11, "simples": 7,
    "cnaes": 2, "motivos": 2, "naturezas": 2, "paises": 2, "qualificacoes": 2, "municipios": 2,
}
ORDEM = ["cnaes", "motivos", "naturezas", "paises", "qualificacoes", "empresas", "simples", "estabelecimentos", "socios"]


def kind_of(filename: str) -> str | None:
    n = filename.lower()
    for k in ["estabelecimentos", "empresas", "socios", "simples", "cnaes", "motivos", "naturezas", "paises",
              "qualificacoes", "municipios"]:
        if n.startswith(k):
            return k
    return None


def _date(v: str):
    v = (v or "").strip()
    if not v or set(v) <= {"0"} or len(v) != 8:
        return None
    try:
        return date(int(v[:4]), int(v[4:6]), int(v[6:]))
    except ValueError:
        return None


def _num(v: str):
    v = (v or "").strip().replace(".", "").replace(",", ".")
    try:
        return float(v) if v else None
    except ValueError:
        return None


def _s(v: str):
    v = (v or "").strip()
    return v or None


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def list_remote(url: str) -> list[str]:
    r = httpx.get(url, timeout=60, follow_redirects=True)
    r.raise_for_status()
    return sorted(set(re.findall(r'href="([^"]+\.zip)"', r.text, flags=re.I)))


def download(url: str, dest: Path) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size > 0:
        return dest
    tmp = dest.with_suffix(".part")
    with httpx.stream("GET", url, timeout=None, follow_redirects=True) as r:
        r.raise_for_status()
        with open(tmp, "wb") as f:
            for chunk in r.iter_bytes(1 << 20):
                f.write(chunk)
    tmp.rename(dest)
    return dest


def iter_rows(zpath: Path, expected_cols: int):
    """Lê o CSV de dentro do zip (latin-1, ';'). Retorna (linhas_ok, erros) via gerador + contador."""
    with zipfile.ZipFile(zpath) as z:
        bad = z.testzip()
        if bad:
            raise ValueError(f"Arquivo corrompido dentro do zip: {bad}")
        for name in z.namelist():
            with z.open(name) as raw:
                reader = csv.reader(io.TextIOWrapper(raw, encoding="latin-1", newline=""), delimiter=";", quotechar='"')
                for row in reader:
                    if len(row) != expected_cols:
                        yield None
                        continue
                    yield row


STAGING = {
    "empresas": "CREATE TEMP TABLE stg (cnpj_basico text, razao_social text, natureza_juridica text, qualificacao_resp text,"
                " capital_social numeric, porte text, ente_federativo text) ON COMMIT DROP",
    "estabelecimentos": "CREATE TEMP TABLE stg (cnpj text, cnpj_basico text, cnpj_ordem text, cnpj_dv text, matriz boolean,"
                        " nome_fantasia text, situacao_cadastral text, data_situacao date, motivo_situacao text,"
                        " cidade_exterior text, pais text, data_inicio date, cnae_principal text, cnaes_secundarios text,"
                        " tipo_logradouro text, logradouro text, numero text, complemento text, bairro text, cep text, uf text,"
                        " municipio_siafi text, ddd1 text, telefone1 text, ddd2 text, telefone2 text, email text,"
                        " situacao_especial text, data_situacao_especial date) ON COMMIT DROP",
    "socios": "CREATE TEMP TABLE stg (cnpj_basico text, tipo text, nome text, cnpj_socio_pj text, qualificacao text,"
              " data_entrada date, pais text, faixa_etaria text) ON COMMIT DROP",
    "simples": "CREATE TEMP TABLE stg (cnpj_basico text, opcao_simples boolean, data_opcao_simples date,"
               " data_exclusao_simples date, opcao_mei boolean) ON COMMIT DROP",
    "dominio": "CREATE TEMP TABLE stg (codigo text, descricao text) ON COMMIT DROP",
}


def transform(kind: str, r: list[str]):
    if kind == "empresas":
        return [r[0].strip().upper(), r[1].strip(), _s(r[2]), _s(r[3]), _num(r[4]), _s(r[5]), _s(r[6])]
    if kind == "estabelecimentos":
        cnpj = (r[0] + r[1] + r[2]).strip().upper()
        return [cnpj, r[0].strip().upper(), r[1].strip(), r[2].strip(), r[3].strip() == "1", _s(r[4]),
                _s(r[5]) and r[5].strip().zfill(2), _date(r[6]), _s(r[7]), _s(r[8]), _s(r[9]), _date(r[10]),
                _s(r[11]), _s(r[12]), _s(r[13]), _s(r[14]), _s(r[15]), _s(r[16]), _s(r[17]), _s(r[18]), _s(r[19]),
                _s(r[20]), _s(r[21]), _s(r[22]), _s(r[23]), _s(r[24]), _s(r[27]) and r[27].strip().lower(),
                _s(r[28]), _date(r[29])]
    if kind == "socios":
        tipo = r[1].strip()
        doc = re.sub(r"\D", "", r[3] or "")
        # Só guarda o documento quando o sócio é PESSOA JURÍDICA. CPF (PF) é descartado.
        return [r[0].strip().upper(), tipo, r[2].strip(), doc if tipo == "1" and len(doc) == 14 else None,
                _s(r[4]), _date(r[5]), _s(r[6]), _s(r[10])]
    if kind == "simples":
        return [r[0].strip().upper(), r[1].strip() == "S", _date(r[2]), _date(r[3]), r[4].strip() == "S"]
    return [r[0].strip(), r[1].strip()]


UPSERT = {
    "cnaes": "INSERT INTO ref.cnaes SELECT DISTINCT ON (codigo) lpad(codigo,7,'0'), descricao FROM stg"
             " ON CONFLICT (codigo) DO UPDATE SET descricao=EXCLUDED.descricao",
    "motivos": "INSERT INTO ref.motivos_situacao SELECT DISTINCT ON (codigo) codigo, descricao FROM stg ON CONFLICT (codigo) DO UPDATE SET descricao=EXCLUDED.descricao",
    "naturezas": "INSERT INTO ref.naturezas_juridicas SELECT DISTINCT ON (codigo) codigo, descricao FROM stg ON CONFLICT (codigo) DO UPDATE SET descricao=EXCLUDED.descricao",
    "paises": "INSERT INTO ref.paises SELECT DISTINCT ON (codigo) codigo, descricao FROM stg ON CONFLICT (codigo) DO UPDATE SET descricao=EXCLUDED.descricao",
    "qualificacoes": "INSERT INTO ref.qualificacoes SELECT DISTINCT ON (codigo) codigo, descricao FROM stg ON CONFLICT (codigo) DO UPDATE SET descricao=EXCLUDED.descricao",
    "empresas": """INSERT INTO ref.empresas (cnpj_basico, razao_social, natureza_juridica, qualificacao_resp, capital_social, porte,
                       ente_federativo, dataset_version_id, atualizado_em)
                   SELECT DISTINCT ON (cnpj_basico) cnpj_basico, razao_social, natureza_juridica, qualificacao_resp, capital_social,
                          porte, ente_federativo, %(v)s, now() FROM stg
                   ON CONFLICT (cnpj_basico) DO UPDATE SET razao_social=EXCLUDED.razao_social,
                     natureza_juridica=EXCLUDED.natureza_juridica, qualificacao_resp=EXCLUDED.qualificacao_resp,
                     capital_social=EXCLUDED.capital_social, porte=EXCLUDED.porte, ente_federativo=EXCLUDED.ente_federativo,
                     dataset_version_id=EXCLUDED.dataset_version_id, atualizado_em=now()""",
    "simples": """UPDATE ref.empresas e SET opcao_simples=s.opcao_simples, data_opcao_simples=s.data_opcao_simples,
                     data_exclusao_simples=s.data_exclusao_simples, opcao_mei=s.opcao_mei
                  FROM (SELECT DISTINCT ON (cnpj_basico) * FROM stg) s WHERE s.cnpj_basico=e.cnpj_basico""",
    "estabelecimentos": """INSERT INTO ref.estabelecimentos (cnpj, cnpj_basico, cnpj_ordem, cnpj_dv, matriz, nome_fantasia,
                       situacao_cadastral, data_situacao, motivo_situacao, cidade_exterior, pais, data_inicio, cnae_principal,
                       tipo_logradouro, logradouro, numero, complemento, bairro, cep, uf, municipio_siafi, codigo_ibge,
                       ddd1, telefone1, ddd2, telefone2, email, situacao_especial, data_situacao_especial,
                       geo, geo_precisao, geo_fonte, dataset_version_id, atualizado_em)
                   SELECT DISTINCT ON (s.cnpj) s.cnpj, s.cnpj_basico, s.cnpj_ordem, s.cnpj_dv, s.matriz, s.nome_fantasia,
                       s.situacao_cadastral, s.data_situacao, s.motivo_situacao, s.cidade_exterior, s.pais, s.data_inicio,
                       lpad(s.cnae_principal,7,'0'), s.tipo_logradouro, s.logradouro, s.numero, s.complemento, s.bairro, s.cep,
                       s.uf, s.municipio_siafi, m.codigo_ibge, s.ddd1, s.telefone1, s.ddd2, s.telefone2, s.email,
                       s.situacao_especial, s.data_situacao_especial,
                       m.centroide, CASE WHEN m.codigo_ibge IS NOT NULL THEN 'municipio' END,
                       CASE WHEN m.codigo_ibge IS NOT NULL THEN 'ibge_municipios' END, %(v)s, now()
                   FROM stg s
                   JOIN ref.empresas emp ON emp.cnpj_basico = s.cnpj_basico
                   LEFT JOIN ref.municipios m ON ltrim(m.codigo_siafi,'0') = ltrim(s.municipio_siafi,'0')
                   ON CONFLICT (cnpj) DO UPDATE SET nome_fantasia=EXCLUDED.nome_fantasia, matriz=EXCLUDED.matriz,
                     situacao_cadastral=EXCLUDED.situacao_cadastral, data_situacao=EXCLUDED.data_situacao,
                     motivo_situacao=EXCLUDED.motivo_situacao, data_inicio=EXCLUDED.data_inicio,
                     cnae_principal=EXCLUDED.cnae_principal, tipo_logradouro=EXCLUDED.tipo_logradouro,
                     logradouro=EXCLUDED.logradouro, numero=EXCLUDED.numero, complemento=EXCLUDED.complemento,
                     bairro=EXCLUDED.bairro, cep=EXCLUDED.cep, uf=EXCLUDED.uf, municipio_siafi=EXCLUDED.municipio_siafi,
                     codigo_ibge=EXCLUDED.codigo_ibge, ddd1=EXCLUDED.ddd1, telefone1=EXCLUDED.telefone1,
                     ddd2=EXCLUDED.ddd2, telefone2=EXCLUDED.telefone2, email=EXCLUDED.email,
                     situacao_especial=EXCLUDED.situacao_especial, data_situacao_especial=EXCLUDED.data_situacao_especial,
                     geo = CASE WHEN ref.estabelecimentos.geo_precisao IN ('endereco','cep')
                                 AND ref.estabelecimentos.cep IS NOT DISTINCT FROM EXCLUDED.cep
                                THEN ref.estabelecimentos.geo ELSE EXCLUDED.geo END,
                     geo_precisao = CASE WHEN ref.estabelecimentos.geo_precisao IN ('endereco','cep')
                                 AND ref.estabelecimentos.cep IS NOT DISTINCT FROM EXCLUDED.cep
                                THEN ref.estabelecimentos.geo_precisao ELSE EXCLUDED.geo_precisao END,
                     dataset_version_id=EXCLUDED.dataset_version_id, atualizado_em=now()""",
    "socios": None,  # tratado em load_socios (substituição por raiz)
}

CNAES_SEC = """
DELETE FROM ref.estabelecimento_cnaes ec USING stg s WHERE ec.cnpj = s.cnpj;
INSERT INTO ref.estabelecimento_cnaes (cnpj, cnae, principal)
SELECT DISTINCT s.cnpj, lpad(c,7,'0'), false FROM stg s
JOIN ref.estabelecimentos e ON e.cnpj = s.cnpj
CROSS JOIN LATERAL unnest(string_to_array(coalesce(s.cnaes_secundarios,''), ',')) AS c
WHERE trim(c) <> '' AND lpad(trim(c),7,'0') <> lpad(coalesce(s.cnae_principal,''),7,'0')
ON CONFLICT DO NOTHING;
INSERT INTO ref.estabelecimento_cnaes (cnpj, cnae, principal)
SELECT DISTINCT s.cnpj, lpad(s.cnae_principal,7,'0'), true FROM stg s JOIN ref.estabelecimentos e ON e.cnpj = s.cnpj
WHERE s.cnae_principal IS NOT NULL
ON CONFLICT (cnpj, cnae) DO UPDATE SET principal = true;
"""


def load_file(conn: psycopg.Connection, kind: str, zpath: Path, version_id: int, log) -> dict:
    expected = LAYOUTS[kind]
    stats = {"arquivo": zpath.name, "tamanho": zpath.stat().st_size, "sha256": sha256_file(zpath),
             "linhas": 0, "erros_layout": 0, "gravadas": 0}
    if kind == "municipios":
        log(f"  {zpath.name}: ignorado (usamos a tabela IBGE↔SIAFI de db/seed/municipios.csv)")
        return stats
    t0 = time.time()
    with conn.transaction():
        conn.execute(STAGING.get(kind, STAGING["dominio"]))
        with conn.cursor().copy("COPY stg FROM STDIN") as cp:
            for row in iter_rows(zpath, expected):
                if row is None:
                    stats["erros_layout"] += 1
                    continue
                stats["linhas"] += 1
                cp.write_row(transform(kind, row))
        if kind == "socios":
            conn.execute("DELETE FROM ref.socios s USING (SELECT DISTINCT cnpj_basico FROM stg) x WHERE s.cnpj_basico = x.cnpj_basico")
            cur = conn.execute("""INSERT INTO ref.socios (cnpj_basico, tipo, nome, cnpj_socio_pj, qualificacao, data_entrada, pais,
                                     faixa_etaria, dataset_version_id)
                                  SELECT s.cnpj_basico, s.tipo, s.nome, s.cnpj_socio_pj, s.qualificacao, s.data_entrada, s.pais,
                                         s.faixa_etaria, %s FROM stg s JOIN ref.empresas e ON e.cnpj_basico=s.cnpj_basico""",
                               (version_id,))
        else:
            cur = conn.execute(UPSERT[kind], {"v": version_id})
        stats["gravadas"] = cur.rowcount
        if kind == "estabelecimentos":
            conn.execute(CNAES_SEC)
    log(f"  {zpath.name}: {stats['linhas']:,} linhas, {stats['gravadas']:,} gravadas, "
        f"{stats['erros_layout']} com layout inválido ({time.time() - t0:.0f}s)")
    return stats


def load_ibge(conn: psycopg.Connection, seed_dir: Path) -> None:
    """Carrega estados e municípios (código IBGE, código SIAFI usado pela RF e centróide)."""
    with conn.transaction():
        with open(seed_dir / "estados.csv", encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                conn.execute("""INSERT INTO ref.estados (codigo_uf, uf, nome, regiao, centroide)
                                VALUES (%s,%s,%s,%s, ST_SetSRID(ST_MakePoint(%s,%s),4326)::geography)
                                ON CONFLICT (codigo_uf) DO UPDATE SET nome=EXCLUDED.nome, regiao=EXCLUDED.regiao,
                                  centroide=EXCLUDED.centroide""",
                             (int(r["codigo_uf"]), r["uf"], r["nome"], r["regiao"], float(r["longitude"]), float(r["latitude"])))
        ufs = {row[0]: row[1] for row in conn.cursor().execute("SELECT codigo_uf, uf FROM ref.estados").fetchall()}
        with open(seed_dir / "municipios.csv", encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                conn.execute("""INSERT INTO ref.municipios (codigo_ibge, codigo_siafi, nome, uf, capital, centroide)
                                VALUES (%s,%s,%s,%s,%s, ST_SetSRID(ST_MakePoint(%s,%s),4326)::geography)
                                ON CONFLICT (codigo_ibge) DO UPDATE SET codigo_siafi=EXCLUDED.codigo_siafi, nome=EXCLUDED.nome,
                                  centroide=EXCLUDED.centroide""",
                             (int(r["codigo_ibge"]), r["siafi_id"].zfill(4), r["nome"], ufs[int(r["codigo_uf"])],
                              r["capital"] == "1", float(r["longitude"]), float(r["latitude"])))


def main(argv=None):
    ap = argparse.ArgumentParser(description="Importa os Dados Abertos do CNPJ da Receita Federal")
    ap.add_argument("--fonte", required=True, help="Pasta local com os .zip ou URL da pasta mensal da RF")
    ap.add_argument("--referencia", required=True, help="Período de referência, ex.: 2026-11")
    ap.add_argument("--somente", default="", help="Tipos separados por vírgula (ex.: empresas,estabelecimentos)")
    ap.add_argument("--cache", default=os.getenv("ETL_CACHE_DIR", "/tmp/aiix-etl"))
    ap.add_argument("--database-url", default=os.getenv("ETL_DATABASE_URL") or os.getenv("DATABASE_URL"))
    args = ap.parse_args(argv)

    somente = {s.strip() for s in args.somente.split(",") if s.strip()}
    logs: list[str] = []

    def log(msg):
        print(msg, flush=True)
        logs.append(msg)

    conn = psycopg.connect(args.database_url, autocommit=True)
    seed_dir = Path(__file__).resolve().parents[3] / "db" / "seed"
    if conn.execute("SELECT count(*) FROM ref.municipios").fetchone()[0] == 0:
        log("Carregando tabela de municípios IBGE/SIAFI…")
        load_ibge(conn, seed_dir)

    vid = conn.execute("INSERT INTO ref.dataset_versions (fonte, referencia) VALUES ('receita_federal_cnpj', %s) RETURNING id",
                       (args.referencia,)).fetchone()[0]
    arquivos: list[dict] = []
    total_l = total_g = total_e = 0
    try:
        if args.fonte.startswith("http"):
            base = args.fonte if args.fonte.endswith("/") else args.fonte + "/"
            names = [n.split("/")[-1] for n in list_remote(base)]
            paths = []
            for n in names:
                if kind_of(n) and (not somente or kind_of(n) in somente):
                    log(f"Baixando {n}…")
                    paths.append(download(base + n, Path(args.cache) / args.referencia / n))
        else:
            paths = sorted(Path(args.fonte).glob("*.zip"))
        by_kind: dict[str, list[Path]] = {}
        for pth in paths:
            k = kind_of(pth.name)
            if k and (not somente or k in somente):
                by_kind.setdefault(k, []).append(pth)
        if not by_kind:
            raise SystemExit("Nenhum arquivo reconhecido na fonte informada.")
        for k in ORDEM + ["municipios"]:
            for pth in by_kind.get(k, []):
                log(f"[{k}] processando {pth.name}")
                st = load_file(conn, k, pth, vid, log)
                arquivos.append(st)
                total_l += st["linhas"]; total_g += st["gravadas"]; total_e += st["erros_layout"]
        conn.execute("ANALYZE ref.empresas; ANALYZE ref.estabelecimentos; ANALYZE ref.estabelecimento_cnaes; ANALYZE ref.socios")
        conn.execute("""UPDATE ref.dataset_versions SET status='success', finalizado_em=now(), arquivos=%s,
                        linhas_lidas=%s, linhas_gravadas=%s, erros=%s, log=%s WHERE id=%s""",
                     (Jsonb(arquivos), total_l, total_g, total_e, "\n".join(logs[-500:]), vid))
        log(f"Concluído: {total_l:,} linhas lidas, {total_g:,} gravadas, {total_e} erros de layout.")
    except BaseException as e:
        conn.execute("""UPDATE ref.dataset_versions SET status='failed', finalizado_em=now(), arquivos=%s, log=%s WHERE id=%s""",
                     (Jsonb(arquivos), "\n".join(logs[-500:] + [f"ERRO: {e!r}"]), vid))
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    sys.exit(main())
