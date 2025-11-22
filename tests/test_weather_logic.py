import pytest
from pydantic import ValidationError

from src.weather_logic import (
    WeatherInput,
    analyze_risk,
    decode_wmo_code,
)


# 1. Testes do Decodificador WMO
@pytest.mark.parametrize(
    "code, expected_text",
    [
        (0, "Céu Limpo"),
        (1, "Nublado"),
        (45, "Neblina"),
        (61, "Chuva"),
        (95, "Tempestade"),
        (999, "Desconhecido"),
    ],
)
def test_decode_wmo_code(code: int, expected_text: str):
    """
    Test whether the translation of the numerical codes is correct

    Args:
        code (int): WMO Code
        expected_text (str): Translated code
    """
    assert decode_wmo_code(code) == expected_text


# ======================================================


# 2. Teste de Validação de Dados
def test_input_validation():
    """
    Test if a input is correct
    """
    input_data = WeatherInput(
        city_name="Teste City",
        weather_code=0,
        wind_speed_kmh=10.0,
        temperature_celsius=25.0,
        precipitation_probability=50,
        precipitation_mm=5.0,
    )

    assert input_data.city_name == "Teste City"


# Teste de valores negativos
def test_input_validation_negative_values():
    """
    Test if Pydantic blocks negative values (g3=0)
    """
    with pytest.raises(ValidationError) as excinfo:
        WeatherInput(
            city_name="Erro City",
            weather_code=0,
            wind_speed_kmh=-10.0,
            temperature_celsius=20.0,
            precipitation_probability=50,
            precipitation_mm=0,
        )

    assert "wind_speed_kmh" in str(excinfo.value)


# Teste se probabilidade ultrapassa 100%
def test_input_validation_probability_overflow():
    """
    Test if Pydantic blocks probability higher than 100
    """
    with pytest.raises(ValidationError) as excinfo:
        WeatherInput(
            city_name="Erro City",
            weather_code=0,
            wind_speed_kmh=10,
            temperature_celsius=20,
            precipitation_probability=150,
            precipitation_mm=0,
        )

    assert "precipitation_probability" in str(excinfo.value)


# ======================================================


# 3. Teste de regra de negócio


# --- CENÁRIOS VERMELHOS (CRÍTICOS) ---
def test_risk_red_thunderstorm():
    """Storm should trigger RED alert."""
    data = WeatherInput(
        city_name="Red City",
        weather_code=95,  # Thunderstorm
        wind_speed_kmh=10.0,
        temperature_celsius=20.0,
        precipitation_probability=90,
        precipitation_mm=5.0,
    )
    result = analyze_risk(data)
    assert result.risk_level == "VERMELHO"
    assert result.should_alert is True
    assert "Tempestade Detectada" in result.message


def test_risk_red_extreme_wind():
    """Winds above 70km/h should trigger a RED alert (even in sunny weather)."""
    data = WeatherInput(
        city_name="Windy City",
        weather_code=0,  # Sol
        wind_speed_kmh=75.0,  # Perigo (>70)
        temperature_celsius=20.0,
        precipitation_probability=0,
        precipitation_mm=0,
    )
    result = analyze_risk(data)
    assert result.risk_level == "VERMELHO"
    assert "Vento Perigoso" in result.message


def test_risk_red_torrential_rain():
    """Rainfall exceeding 50mm should trigger a RED alert."""
    data = WeatherInput(
        city_name="Rain City",
        weather_code=61,
        wind_speed_kmh=10.0,
        temperature_celsius=30.0,
        precipitation_probability=100,
        precipitation_mm=60.0,  # Perigo (>50)
    )
    result = analyze_risk(data)
    assert result.risk_level == "VERMELHO"
    assert "Chuva Torrencial" in result.message


# --- CENÁRIOS AMARELOS (ATENÇÃO) ---
def test_risk_yellow_rain():
    """Normal rainfall should trigger a YELLOW alert."""
    data = WeatherInput(
        city_name="Rain City",
        weather_code=61,  # Rain
        wind_speed_kmh=10.0,
        temperature_celsius=15.0,
        precipitation_probability=60,
        precipitation_mm=5.0,
    )
    result = analyze_risk(data)
    assert result.risk_level == "AMARELO"
    assert result.should_alert is True


def test_risk_yellow_high_probability():
    """A probability of rain > 80% should trigger a YELLOW alert (preventive)."""
    data = WeatherInput(
        city_name="Rain City",
        weather_code=1,  # Nublado
        wind_speed_kmh=10.0,
        temperature_celsius=20.0,
        precipitation_probability=85,  # Alerta (>80)
        precipitation_mm=0,
    )
    result = analyze_risk(data)
    assert result.risk_level == "AMARELO"


def test_risk_yellow_moderate_wind():
    """Winds above 40km/h should trigger a YELLOW alert."""
    data = WeatherInput(
        city_name="Windy Point",
        weather_code=0,
        wind_speed_kmh=45.0,  # Alerta (>40)
        temperature_celsius=20.0,
        precipitation_probability=0,
        precipitation_mm=0,
    )
    result = analyze_risk(data)
    assert result.risk_level == "AMARELO"


# --- CENÁRIO VERDE (NORMAL) ---
def test_risk_green_safe():
    """A beautiful day should be GREEN."""
    data = WeatherInput(
        city_name="Green City",
        weather_code=0,  # Clear Sky
        wind_speed_kmh=10.0,
        temperature_celsius=25.0,
        precipitation_probability=0,
        precipitation_mm=0,
    )
    result = analyze_risk(data)
    assert result.risk_level == "VERDE"
    assert result.should_alert is False
