import json
import sys
from typing import Literal

from pydantic import BaseModel, Field, ValidationError

from src.logger import setup_logger

logger = setup_logger("ClimaLogistica")


def decode_wmo_code(code: int) -> str:
    """
    Decode WMO Codes

    - Clear Sky: [0]
    - Cloudy: [1, 2, 3]
    - Fog: [45, 48]
    - Rain: [51, 53, 55, 61, 63, 65, 80, 81, 82]
    - Thunderstorm: [95, 96, 99]

    Args:
        code (int): WMO Code

    Returns:
        str: Weather Status
    """
    clear_sky: list = [0]
    cloudy: list = [1, 2, 3]
    fog: list = [45, 48]
    rain: list = [51, 53, 55, 61, 63, 65, 80, 81, 82]
    thunderstorm: list = [95, 96, 99]

    if code in clear_sky:
        return "Céu Limpo"
    elif code in cloudy:
        return "Nublado"
    elif code in fog:
        return "Neblina"
    elif code in rain:
        return "Chuva"
    elif code in thunderstorm:
        return "Tempestade"
    else:
        return "Desconhecido"


# Definir formatos de Input
class WeatherInput(BaseModel):
    """
    Define Inputs format

    Args:
        BaseModel (pydantic.BaseModel): A base class for creating Pydantic models
    """

    city_name: str
    weather_code: int
    wind_speed_kmh: float = Field(..., ge=0, description="Velocidade do vento em Km/h")
    temperature_celsius: float

    precipitation_probability: int = Field(
        ..., ge=0, le=100, description="% chance de chuva"
    )
    precipitation_mm: float = Field(..., ge=0, description="Volume de chuva em mm")

    @property
    def condition(self) -> str:
        return decode_wmo_code(self.weather_code)


# Definir formatos de Output
class RiskAnalysisOutput(BaseModel):
    """
    Define Outputs format

    Args:
        BaseModel (pydantic.BaseModel): A base class for creating Pydantic models
    """

    risk_level: Literal["VERDE", "AMARELO", "VERMELHO"]
    should_alert: bool
    message: str
    logistics_action: str


def analyze_risk(data: WeatherInput) -> RiskAnalysisOutput:
    """
    Apply logistics business rules based on weather conditions

    Rules:
    - VERMELHO (red): Thunderstorm or wind speed >= 70 Km/h
    - AMARELO (yellow): Rain/Drizzle or wind speed > 40 Km/h
    - VERDE (green): Any other condition

    Args:
        data (WeatherInput): Base Model with the inputs format

    Returns:
        RiskAnalysisOutput: Base Model with the outputs format
    """
    logger.info(
        f"Analisando cidade: {data.city_name} | "
        f"Condição: {data.condition} | "
        f"Chuva: {data.precipitation_mm} ({data.precipitation_probability}%) | "
        f"Vento: {data.wind_speed_kmh} Km/h"
    )

    condition_normalized: str = data.condition.lower()

    # RED LEVEL
    red_level: dict = {"wind": 70.0, "precipitation": 50}
    red_condition: bool = (
        "tempestade" in condition_normalized
        or data.wind_speed_kmh >= red_level["wind"]
        or data.precipitation_mm >= red_level["precipitation"]
    )

    # YELLOW LEVEL
    yellow_level: dict = {
        "wind": 40.0,
        "precipitation": 10,
        "precipitation_probability": 80,
    }
    yellow_condition: bool = (
        any(x in condition_normalized for x in ["chuva"])
        or data.wind_speed_kmh > yellow_level["wind"]
        or data.precipitation_mm >= yellow_level["precipitation"]
        or data.precipitation_probability >= yellow_level["precipitation_probability"]
    )

    # Risk Level RED
    if red_condition:
        reason = []
        if data.precipitation_mm >= red_level["precipitation"]:
            reason.append(f"Chuva Torrencial: {data.precipitation_mm} mm")
        if data.wind_speed_kmh >= red_level["wind"]:
            reason.append(f"Vento Perigoso: {data.wind_speed_kmh} Km/h")
        if "tempestade" in condition_normalized:
            reason.append("Tempestade Detectada")

        msg = f"PERIGO: {' + '.join(reason)}."

        logger.warning(f"Risco CRÍTICO detectado em {data.city_name}: {msg}")
        return RiskAnalysisOutput(
            risk_level="VERMELHO",
            should_alert=True,
            message=msg,
            logistics_action="PARAR FROTA. Risco de alagamento ou tombamento. "
            "Procure lugar seguro",
        )

    # Risk Level YELLOW
    if yellow_condition:
        msg = (
            f"ATENÇÃO: Chuva ({data.precipitation_mm}mm "
            f"({data.precipitation_probability}%) | "
            f"Vento: {data.wind_speed_kmh}"
        )
        logger.info(f"Risco MODERADO detectado em {data.city_name}: {msg}")
        return RiskAnalysisOutput(
            risk_level="AMARELO",
            should_alert=True,
            message=msg,
            logistics_action="REDOBRAR ATENÇÃO. Verificar vedação do baú.",
        )

    # Risk Level GREEN
    logger.debug(f"Sem riscos para {data.city_name}.")
    return RiskAnalysisOutput(
        risk_level="VERDE",
        should_alert=False,
        message=f"Condições favoráveis para transporte. Céu: {data.condition}",
        logistics_action="Seguir operação normal.",
    )


def main() -> None:
    logger.info("Pipeline de Análise Meteorológica Iniciado")

    try:
        # n8n will send the JSON as the first system argument (sys.argv[1])
        if len(sys.argv) < 2:
            logger.error("Nenhum argumento JSON fornecido.")
            raise ValueError("JSON input required")

        input_json = sys.argv[1]
        logger.debug(f"Payload recebido (raw): {input_json}")

        raw_data = json.loads(input_json)
        weather_data = WeatherInput(**raw_data)

        result = analyze_risk(weather_data)

        logger.info(f"Análise concluída com sucesso. Resultado: {result.risk_level}")

        print(result.model_dump_json())

    except ValidationError as e:
        logger.error(f"Erro de Validação Pydantic: {e.errors()}")
        # Return an error JSON for n8n to handle.
        error_res = {"error": "Validation Error", "details": str(e)}
        print(json.dumps(error_res))
        sys.exit(1)

    except Exception as e:
        logger.exception("Erro não tratado na execução do script")
        error_res = {"error": "Internal Server Error", "msg": str(e)}
        print(json.dumps(error_res))
        sys.exit(1)


if __name__ == "__main__":
    main()
