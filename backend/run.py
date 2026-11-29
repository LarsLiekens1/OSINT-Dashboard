# Backend entry point: shows the banner and starts uvicorn with quiet logging.
#   python run.py            -> normal start
#   python run.py --reload   -> restarts automatically on code changes (development)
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
        access_log=False,     # our own middleware already logs every request
        log_level="warning",  # only warnings/errors from uvicorn itself
    )
