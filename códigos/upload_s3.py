import io
import json
from datetime import datetime

import boto3
import pandas as pd
import mysql.connector
from dotenv import load_dotenv
import os

load_dotenv()

DB_CONFIG = {
    "host": os.getenv("DB_HOST"),
    "user": os.getenv("DB_USER"),
    "password": os.getenv("DB_PASSWORD"),
    "database": os.getenv("DB_NAME"),
}

BUCKET = os.getenv("S3_BUCKET")
AWS_REGION = os.getenv("AWS_REGION", "us-east-1")

conn = mysql.connector.connect(**DB_CONFIG)

s3 = boto3.client("s3", region_name=AWS_REGION)


def upload_buffer(buffer, s3_key):
    buffer.seek(0)
    s3.upload_fileobj(buffer, BUCKET, s3_key)
    print(f"Uploaded: s3://{BUCKET}/{s3_key}")


def df_to_csv_buffer(df):
    buffer = io.StringIO()
    df.to_csv(buffer, index=False)
    return io.BytesIO(buffer.getvalue().encode())


def exportar_motoristas():
    query = """
        SELECT
            m.nome,
            v.placa,
            COUNT(pg.id)                 AS total_posicoes,
            ROUND(AVG(pg.velocidade), 2) AS velocidade_media,
            ROUND(MAX(pg.velocidade), 2) AS velocidade_maxima,
            COUNT(a.id)                  AS total_alertas
        FROM motoristas m
        JOIN veiculos v
            ON v.motorista_id = m.id
        LEFT JOIN viagens vi
            ON vi.veiculo_id = v.id
        LEFT JOIN posicoes_gps pg
            ON pg.viagem_id = vi.id
        LEFT JOIN alertas a
            ON a.veiculo_id = v.id
        GROUP BY m.id, v.id
    """

    df = pd.read_sql(query, conn)
    filename = f"motoristas_{datetime.now():%Y%m%d}.csv"
    upload_buffer(df_to_csv_buffer(df), f"motoristas/{filename}")


def exportar_alertas():
    query = """
        SELECT
            a.criado_em,
            v.placa,
            a.tipo,
            a.mensagem,
            a.criticidade
        FROM alertas a
        JOIN veiculos v
            ON v.id = a.veiculo_id
    """

    df = pd.read_sql(query, conn)
    filename = f"alertas_{datetime.now():%Y%m%d}.csv"
    upload_buffer(df_to_csv_buffer(df), f"alertas/{filename}")


def exportar_tracklogs_csv():
    viagens = pd.read_sql("SELECT id FROM viagens", conn)

    for viagem_id in viagens["id"]:
        query = """
            SELECT
                criado_em,
                latitude,
                longitude,
                velocidade,
                combustivel
            FROM posicoes_gps
            WHERE viagem_id = %s
            ORDER BY criado_em
        """

        df = pd.read_sql(query, conn, params=(int(viagem_id),))

        if df.empty:
            continue

        filename = f"viagem_{viagem_id}.csv"
        upload_buffer(df_to_csv_buffer(df), f"tracklogs/csv/{filename}")


def exportar_tracklogs_geojson():
    viagens = pd.read_sql("SELECT id FROM viagens", conn)

    for viagem_id in viagens["id"]:
        query = """
            SELECT
                latitude,
                longitude
            FROM posicoes_gps
            WHERE viagem_id = %s
            ORDER BY criado_em
        """

        df = pd.read_sql(query, conn, params=(int(viagem_id),))

        if df.empty:
            continue

        coordinates = [
            [float(row["longitude"]), float(row["latitude"])]
            for _, row in df.iterrows()
        ]

        geojson = {
            "type": "Feature",
            "properties": {"viagem_id": int(viagem_id)},
            "geometry": {
                "type": "LineString",
                "coordinates": coordinates,
            },
        }

        filename = f"viagem_{viagem_id}.geojson"
        buffer = io.BytesIO(json.dumps(geojson, indent=2).encode())
        upload_buffer(buffer, f"tracklogs/geojson/{filename}")


def main():
    print("Gerando relatórios...")

    exportar_motoristas()
    exportar_alertas()
    exportar_tracklogs_csv()
    exportar_tracklogs_geojson()

    print("Exportação concluída.")


if __name__ == "__main__":
    main()