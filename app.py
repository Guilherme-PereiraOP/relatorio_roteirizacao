import logging
import math
import os
import re
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlparse

from databricks import sql
from databricks.sdk.core import Config
from flask import Flask, jsonify, request, send_from_directory

app = Flask(__name__, static_folder=None)
VIEW = "brewdat_uc_saz_business_dev.log_distribuicao.vw_relatorio_romaneio"
COLUMNS = (
    "route_date", "sessao", "cod_filial", "frota", "canal", "mapa",
    "vehicle_license_plate", "avg_perc_capacity", "avg_perc_weight",
    "avg_quantity_of_deliveries", "avg_route_time_min", "avg_distance_km",
)
MAX_ROWS = 50000


def serialize(value):
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, Decimal):
        return str(value) if value.is_finite() else None
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return value


@app.after_request
def response_headers(response):
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


@app.get("/")
def home():
    return send_from_directory(Path(__file__).resolve().parent, "index.html")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/api/roteirizacao")
def routes():
    conditions, params = [], []
    start, end = request.args.get("inicio"), request.args.get("fim")
    try:
        start = date.fromisoformat(start) if start else None
        end = date.fromisoformat(end) if end else None
        if start and end and start > end:
            raise ValueError()
    except ValueError:
        return jsonify(error="Informe datas válidas e em ordem."), 400
    if start:
        conditions.append("route_date >= CAST(? AS DATE)")
        params.append(start.isoformat())
    if end:
        conditions.append("route_date < date_add(CAST(? AS DATE), 1)")
        params.append(end.isoformat())
    where = " WHERE " + " AND ".join(conditions) if conditions else ""
    statement = f"SELECT {', '.join(COLUMNS)} FROM {VIEW}{where} LIMIT {MAX_ROWS + 1}"
    warehouse_id = os.getenv("DATABRICKS_WAREHOUSE_ID", "")
    if not re.fullmatch(r"[0-9a-fA-F]+", warehouse_id):
        return jsonify(error="Configure o recurso SQL Warehouse com a chave sql-warehouse."), 503
    try:
        config = Config(auth_type="oauth-m2m")
        hostname = urlparse(config.host).hostname
        with sql.connect(server_hostname=hostname,
                         http_path=f"/sql/1.0/warehouses/{warehouse_id}",
                         credentials_provider=lambda: config.authenticate) as connection:
            with connection.cursor() as cursor:
                cursor.execute(statement, params)
                rows = cursor.fetchall()
        if len(rows) > MAX_ROWS:
            return jsonify(error="O recorte ultrapassa 50.000 registros. Selecione um período menor e clique em Atualizar."), 422
        data = [dict(zip(COLUMNS, map(serialize, row))) for row in rows]
        return jsonify(data=data)
    except Exception as exc:
        logging.exception("Falha na consulta de roteirização")
        error = str(exc).upper()
        if "UNRESOLVED_COLUMN" in error:
            return jsonify(error="As colunas da view não correspondem ao painel. Confira o DESCRIBE TABLE e ajuste o SELECT conforme o README."), 502
        return jsonify(error="Não foi possível consultar a view. Verifique as permissões da identidade do app no Warehouse e no Unity Catalog e consulte os logs do app."), 502
