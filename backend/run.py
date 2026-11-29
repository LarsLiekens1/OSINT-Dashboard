# Startpunt van de backend: toont de banner en start uvicorn met een rustige log.
#   python run.py            -> normaal starten
#   python run.py --reload   -> herstart automatisch bij codewijzigingen (development)
import sys

import uvicorn

import config
import terminal
from main import TOOLS

if __name__ == "__main__":
    terminal.print_banner(config.HOST, config.PORT, TOOLS)
    uvicorn.run(
        "main:app",
        host=config.HOST,
        port=config.PORT,
        reload="--reload" in sys.argv,
        access_log=False,     # onze eigen middleware logt al elk request
        log_level="warning",  # alleen waarschuwingen/fouten van uvicorn zelf
    )
