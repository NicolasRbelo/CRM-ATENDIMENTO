from datetime import timedelta

import boto3
from botocore.client import Config


class SupabaseStorage:
    """Cliente S3 apontado para o Storage do Supabase (S3-compatible).

    O bucket precisa existir de antemão — crie-o no painel do Supabase
    (Storage > Buckets) e gere as chaves S3 em Storage > Settings > S3
    Connection. Supabase exige "path-style addressing", por isso o Config
    abaixo força `addressing_style="path"`.
    """

    def __init__(
        self,
        endpoint_url: str,
        access_key: str,
        secret_key: str,
        bucket: str,
        region: str,
    ) -> None:
        self._client = boto3.client(
            "s3",
            endpoint_url=endpoint_url,
            aws_access_key_id=access_key,
            aws_secret_access_key=secret_key,
            region_name=region,
            config=Config(signature_version="s3v4", s3={"addressing_style": "path"}),
        )
        self._bucket = bucket

    def salvar(self, chave: str, conteudo: bytes, mimetype: str) -> str:
        self._client.put_object(
            Bucket=self._bucket, Key=chave, Body=conteudo, ContentType=mimetype
        )
        return chave

    def url_assinada(self, chave: str, expira_segundos: int = 3600) -> str:
        return self._client.generate_presigned_url(
            "get_object",
            Params={"Bucket": self._bucket, "Key": chave},
            ExpiresIn=expira_segundos,
        )


def build_storage(settings) -> SupabaseStorage:
    return SupabaseStorage(
        endpoint_url=settings.SUPABASE_S3_ENDPOINT,
        access_key=settings.SUPABASE_S3_ACCESS_KEY,
        secret_key=settings.SUPABASE_S3_SECRET_KEY,
        bucket=settings.SUPABASE_STORAGE_BUCKET,
        region=settings.SUPABASE_S3_REGION,
    )
