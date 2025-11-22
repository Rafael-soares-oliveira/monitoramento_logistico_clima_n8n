import json
import logging
import sys

import pytest

from src.weather_logic import main

# Dados de exemplo
VALID_PAYLOAD = json.dumps(
    {
        "city_name": "Test City",
        "weather_code": 0,
        "wind_speed_kmh": 10.0,
        "temperature_celsius": 25.0,
        "precipitation_probability": 0,
        "precipitation_mm": 0.0,
    }
)


def test_main_sucess_flow(monkeypatch, capsys, caplog):
    """
    It simulates a perfect execution where n8n sends the correct JSON.

    Args:
        monkeypatch: Monkeypatch allows you to temporarily replace the value of \
        sys.argv with a fake value that you invented, only for that specific test.
        
        capsys: Capsys places a "listener" on stdout (standard output/print) \
        and stderr (error output/log). It records everything your code prints.

        caplog: It intercepts the messages directly in the Python logging system, \
        regardless of where the stream is pointing.
    """
    # 1. Configura o caplog para capturar logs de nível INFO ou superior
    caplog.set_level(logging.INFO)

    # 2. Simula os argumentos da linha de comando: [nome_do_script, json_string]
    monkeypatch.setattr(sys, "argv", ["scripts.py", VALID_PAYLOAD])

    # 3. Executa a main()
    main()

    # 4. Captura o que foi impresso no terminal (stdout)
    captured = capsys.readouterr()

    # 5. Verifica stdout
    try:
        output_json = json.loads(captured.out)
        assert output_json["risk_level"] == "VERDE"
        assert output_json["should_alert"] is False
    except json.JSONDecodeError:
        pytest.fail(
            f"O script não imprimiu um JSON válido no stdout. Saída: {captured.out}"
        )

    # 5. Verifica stderr (Logs) - Opcional, mas bom para garantir que logs estão saindo
    assert "ClimaLogistica" in caplog.text
    assert "Análise concluída com sucesso" in caplog.text


def test_main_missing_arguments(monkeypatch, capsys):
    """
    Simulates the error that occurs when the user forgets to pass the JSON in the \
    argument.
    Should exit with error code 1.

    Args:
        monkeypatch (_type_): _description_
        capsys (_type_): _description_
    """
    monkeypatch.setattr(sys, "argv", ["script.py"])

    # Espera que o script chame sys.exit(1)
    with pytest.raises(SystemExit) as exit_info:
        main()

    assert exit_info.value.code == 1

    # Verifica se o erro foi impresso no stdout
    captured = capsys.readouterr()
    assert "JSON input required" in captured.out


def test_main_invalid_json_format(monkeypatch, capsys):
    """
    Simulates sending a broken JSON (e.g., missing closing braces).

    Args:
        monkeypatch (_type_): _description_
        capsys (_type_): _description_
    """
    bad_json = "{'city': 'Broken JSON..."
    monkeypatch.setattr(sys, "argv", ["script.py", bad_json])

    with pytest.raises(SystemExit) as exit_info:
        main()

    assert exit_info.value.code == 1

    captured = capsys.readouterr()
    assert "Internal Server Error" in captured.out


def test_main_pydantic_validation_error(monkeypatch, capsys):
    """
    It simulates a valid JSON, but with incorrect data (e.g., negative wind).

    Args:
        monkeypatch (_type_): _description_
        capsys (_type_): _description_
    """
    # JSON com vento negativo (inválido pelo Pydantic)
    invalid_data = json.dumps(
        {
            "city_name": "Test City",
            "weather_code": 0,
            "wind_speed_kmh": -50.0,
            "temperature_celsius": 25.0,
            "precipitation_probability": 0,
            "precipitation_mm": 0.0,
        }
    )

    monkeypatch.setattr(sys, "argv", ["script.py", invalid_data])

    with pytest.raises(SystemExit) as exit_info:
        main()

    assert exit_info.value.code == 1

    captured = capsys.readouterr()
    # Verifica se o erro retornado detalha a validação
    output_json = json.loads(captured.out)
    assert output_json["error"] == "Validation Error"
    # Verifica se o detalhe menciona o campo errado
    assert "wind_speed_kmh" in str(output_json["details"])
