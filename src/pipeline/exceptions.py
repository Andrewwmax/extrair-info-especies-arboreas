"""Exceções customizadas do pipeline."""


class ErroExtracaoPDF(Exception):
    """Lançado quando o PDF não pode ser lido ou está corrompido."""


class ErroCarregamentoGPKG(Exception):
    """Lançado quando o GeoPackage não pode ser carregado."""


class ErroExportacaoGPKG(Exception):
    """Lançado quando falha a exportação do GeoPackage enriquecido."""


class ErroConfiguracaoLLM(Exception):
    """Lançado quando a API key está ausente ou inválida (HTTP 401)."""


class ErroLimiteLLM(Exception):
    """
    Lançado quando a API retorna HTTP 429 (rate limit).
    Este é um ERRO CATASTRÓFICO — encerra toda a pipeline imediatamente.
    """


class ErroRespostaLLM(Exception):
    """Lançado quando a resposta da LLM é inválida (JSON malformado, etc.)."""


class ErroConfiguracaoLog(Exception):
    """Lançado quando o diretório de log não tem permissão de escrita."""


class ErroProcessamentoGeoespacial(Exception):
    """Lançado quando falha uma operação geoespacial (buffer, dissolve, smooth, etc.)."""
