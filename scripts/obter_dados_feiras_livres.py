import json
import logging
import os
import shutil
import sys
import tempfile

import requests

from config import (
    feira_livre_layer_id,
    nome_arquivo_saida,
    output_srid_wgs84,
    pasta_destino_saida,
    url_geosampa_geoserver,
)

PROPRIEDADES_UTILIZADAS = (
    "cd_tipo_categoria",
    "nm_equipamento",
    "qt_equipamento",
    "tx_dia_funcionamento",
    "tx_endereco_equipamento",
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)


def obter_dados_feiras_livres():
    url_get = url_geosampa_geoserver
    params = {
        "service": "WFS",
        "version": "1.1.0",
        "request": "GetFeature",
        "typeName": feira_livre_layer_id,
        "outputFormat": "application/json",
        "srsName": output_srid_wgs84,
    }

    logging.info("-" * 80)
    logging.info(f"Requisitando os dados das feiras livres... {url_get}")
    logging.info(f"Parâmetros: {params}")

    response = requests.get(
        url_get,
        params=params,
        timeout=30,
    )
    logging.info(f"HTTP Status Code: {response.status_code}")
    response.raise_for_status()

    try:
        json_data = response.json()
    except requests.exceptions.JSONDecodeError:
        logging.exception(
            "Falha ao decodificar a resposta JSON. URL: %s, status HTTP: %s",
            response.url,
            response.status_code,
        )
        logging.error("Conteúdo da resposta: %s", response.text)
        raise

    for feature in json_data["features"]:
        properties = feature.get("properties")
        if not isinstance(properties, dict):
            raise ValueError(
                "Uma feição retornada pelo GeoSampa não tem propriedades válidas."
            )
        feature["properties"] = {
            name: properties[name]
            for name in PROPRIEDADES_UTILIZADAS
            if name in properties
        }

    logging.info(f"Quantidade de feiras existentes: {len(json_data['features'])}")

    salvar_dados_feiras_livres(json_data)
    logging.info("Dados salvos com sucesso")

    copiar_dados_para_pasta_web()
    logging.info("Dados copiados para a pasta web com sucesso")

    logging.info("-" * 80)


def salvar_dados_feiras_livres(json_data):
    pasta_script = os.path.dirname(os.path.abspath(__file__))
    file_path = os.path.join(pasta_script, pasta_destino_saida, nome_arquivo_saida)
    pasta_saida = os.path.dirname(file_path)
    os.makedirs(pasta_saida, exist_ok=True)

    caminho_temporario = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=pasta_saida, delete=False
        ) as arquivo_temporario:
            caminho_temporario = arquivo_temporario.name
            json.dump(
                json_data,
                arquivo_temporario,
                ensure_ascii=False,
                separators=(",", ":"),
            )

        os.replace(caminho_temporario, file_path)
        caminho_temporario = None
    finally:
        if caminho_temporario is not None and os.path.exists(caminho_temporario):
            os.remove(caminho_temporario)

    logging.info(f"Dados salvos em: {file_path}")


def copiar_dados_para_pasta_web():
    logging.info("Copiando arquivo para a pasta web/data...")

    pasta_script = os.path.dirname(os.path.abspath(__file__))
    arquivo_saida = os.path.join(pasta_script, pasta_destino_saida, nome_arquivo_saida)
    pasta_web_data = os.path.join(pasta_script, "..", "web", "data")
    os.makedirs(pasta_web_data, exist_ok=True)

    caminho_destino = os.path.join(pasta_web_data, nome_arquivo_saida)
    caminho_temporario = None
    try:
        with tempfile.NamedTemporaryFile(
            dir=pasta_web_data, delete=False
        ) as arquivo_temporario:
            caminho_temporario = arquivo_temporario.name

        shutil.copy2(arquivo_saida, caminho_temporario)
        os.replace(caminho_temporario, caminho_destino)
        caminho_temporario = None
    finally:
        if caminho_temporario is not None and os.path.exists(caminho_temporario):
            os.remove(caminho_temporario)

    logging.info(f"Arquivo copiado para: {caminho_destino}")


if __name__ == "__main__":
    obter_dados_feiras_livres()
