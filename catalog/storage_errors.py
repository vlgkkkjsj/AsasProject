import logging

from boto3.exceptions import S3UploadFailedError

from botocore.exceptions import (
    BotoCoreError,
    ClientError,
)

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction


logger = logging.getLogger(__name__)


STORAGE_ERRORS = (
    BotoCoreError,
    ClientError,
    S3UploadFailedError,
    OSError,
)


def save_catalog_form(form, save_callback=None):

    try:

        with transaction.atomic():

            if save_callback is not None:

                return save_callback(form)

            return form.save()

    except ValidationError as exc:

        form.add_error(
            None,
            " ".join(exc.messages)
        )

    except IntegrityError:

        logger.exception(
            "Conflito ao salvar registro do catálogo."
        )

        form.add_error(
            None,
            "Não foi possível salvar o registro. "
            "Verifique se já existe um cadastro igual."
        )

    except STORAGE_ERRORS:

        logger.exception(
            "Falha no armazenamento de imagens do catálogo."
        )

        form.add_error(
            None,
            "Não foi possível armazenar a fotografia. "
            "Tente novamente ou salve sem a imagem."
        )

    return None