from functools import lru_cache
from urllib.parse import quote_plus

import boto3
from botocore.config import Config
from miniaturas.handler import process_event, thumbnail_name

from .config import settings


@lru_cache
def s3_client(*, browser=False):
    config = settings()
    endpoint = config.s3_public_endpoint if browser else config.s3_endpoint
    credentials = {}
    if config.s3_access_key and config.s3_secret_key:
        credentials.update(
            aws_access_key_id=config.s3_access_key,
            aws_secret_access_key=config.s3_secret_key.get_secret_value(),
        )
    return boto3.client(
        "s3",
        endpoint_url=endpoint,
        region_name=config.s3_region,
        config=Config(
            signature_version="s3v4",
            s3={"addressing_style": "path" if endpoint else "virtual"},
            connect_timeout=3,
            read_timeout=6,
            retries={"max_attempts": 1},
        ),
        **credentials,
    )


def thumbnail_url(product):
    if product.imagen_key and product.imagen_version:
        return "/imagenes/" + thumbnail_name(product.imagen_key, product.imagen_version)
    return None


def process_local_upload(s3, bucket, key, version):
    event = {
        "Records": [
            {
                "s3": {
                    "bucket": {"name": bucket},
                    "object": {
                        "key": quote_plus(key),
                        "versionId": version,
                    },
                }
            }
        ]
    }
    return process_event(event, s3)["procesadas"] == 1
