from rest_framework.exceptions import APIException


class ConflitoEstadoFinanceiroError(APIException):
    status_code = 409
    default_detail = "Operação não concluída porque o registro já foi alterado por outra requisição."
    default_code = "conflict"
