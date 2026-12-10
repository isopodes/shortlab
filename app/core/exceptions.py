class ShortlabError(Exception):
    """Erro base da aplicacao SHORTLAB."""


class DatabaseError(ShortlabError):
    """Erro relacionado ao banco de dados SQLite."""


class ProjectError(ShortlabError):
    """Erro relacionado ao gerenciamento de projetos."""


class ProjectNotFoundError(ProjectError):
    """Projeto nao encontrado no banco ou no disco."""


class ValidationError(ShortlabError):
    """Dados invalidos ou inconsistentes."""


class MediaError(ShortlabError):
    """Erro relacionado a inspecao, importacao ou processamento de midia."""