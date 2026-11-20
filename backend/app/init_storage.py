from time import sleep

from botocore.exceptions import BotoCoreError, ClientError

from .config import settings
from .storage import s3_client


def main():
    config = settings()
    if config.app_env not in {"local", "test"} or not config.s3_endpoint:
        raise SystemExit("Este comando requiere un servidor compatible S3 local.")
    client = s3_client()
    for attempt in range(30):
        try:
            buckets = client.list_buckets()["Buckets"]
            if not any(item["Name"] == config.s3_bucket for item in buckets):
                client.create_bucket(Bucket=config.s3_bucket)
            client.put_bucket_versioning(
                Bucket=config.s3_bucket, VersioningConfiguration={"Status": "Enabled"}
            )
            print("Bucket local privado y versionado disponible.")
            return
        except (BotoCoreError, ClientError):
            if attempt == 29:
                raise SystemExit("MinIO no está disponible o rechazó la configuración.") from None
            sleep(2)


if __name__ == "__main__":
    main()
