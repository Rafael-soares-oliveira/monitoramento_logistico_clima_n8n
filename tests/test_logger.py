import logging
import sys
import uuid
from unittest.mock import MagicMock, patch

import pytest

from src.logger import setup_logger


def test_logger_setup_with_mock(tmp_path):
    """_summary_

    Args:
        tmp_path: Creates a temporary directory. Automatically recognized by pytest
    """
    unique_name = f"TestLogger_{uuid.uuid4()}"
    log_dir = tmp_path / "logs"

    # O Patch deve ser onde a classe é IMPORTADA/USADA (src.logger)
    target_patch = "src.logger.TimedRotatingFileHandler"

    with patch(target_patch) as MockHandlerClass:
        # Configura o mock para retornar uma instância válida de Handler
        mock_instance = MagicMock(spec=logging.Handler)
        MockHandlerClass.return_value = mock_instance

        # Executa a função
        logger = setup_logger(unique_name, log_dir=str(log_dir))

        # 1. Verifica pasta
        assert log_dir.exists()

        # 2. Verifica se a classe foi chamada (AGORA VAI FUNCIONAR)
        MockHandlerClass.assert_called_once()

        # 3. Verifica argumentos
        call_args = MockHandlerClass.call_args
        kwargs = call_args.kwargs

        assert str(log_dir) in kwargs["filename"]
        assert kwargs["when"] == "MIDNIGHT"

        # 4. Verifica se a instância Mockada foi adicionada ao logger
        assert mock_instance in logger.handlers
        assert logger.name == unique_name


def test_logger_invalid_name():
    """
    Test if the logger raises error when name is empty
    """
    with pytest.raises(
        ValueError, match="Nome atribuído ao logger não deve estar vazio."
    ):
        setup_logger("")


def test_logger_stderr_handler():
    """
    Test if the logger is writing in stderr (not in stdout)
    """
    logger = setup_logger("StreamTest", log_dir="logs")

    # Procura por StreamHandler na lista
    stream_handler = next(
        (h for h in logger.handlers if isinstance(h, logging.StreamHandler)), None
    )

    assert stream_handler is not None
    assert stream_handler.stream == sys.stderr


def test_logger_duplicated():
    """
    Test whether calling the setup twice does not duplicate the handlers
    """
    logger_name = "DuplicatedLogger"
    logger1 = setup_logger(logger_name)
    num_handlers_initial = len(logger1.handlers)

    logger2 = setup_logger(logger_name)

    assert len(logger2.handlers) == num_handlers_initial
    assert logger1 is logger2
