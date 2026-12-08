from observability.logging_config import configure_logging


def test_configure_logging_writes_to_file(tmp_path):
    log_file = tmp_path / "test.log"
    test_logger = configure_logging(log_file)
    try:
        test_logger.info("test event")
        for handler in test_logger.handlers:
            handler.flush()

        assert log_file.exists()
        assert "test event" in log_file.read_text(encoding="utf-8")
    finally:
        configure_logging()


def test_configure_logging_is_idempotent(tmp_path):
    log_file = tmp_path / "idempotent.log"
    try:
        first_logger = configure_logging(log_file)
        handler_count = len(first_logger.handlers)
        second_logger = configure_logging(log_file)

        assert first_logger is second_logger
        assert len(second_logger.handlers) == handler_count
    finally:
        configure_logging()
