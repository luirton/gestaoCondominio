from rest_framework.pagination import PageNumberPagination


class StandardFlexiblePagination(PageNumberPagination):
    """Pagina??o padr?o com tamanho configur?vel e limite seguro."""
    page_size = 50
    page_size_query_param = "page_size"
    max_page_size = 200
