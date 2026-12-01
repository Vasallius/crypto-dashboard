import logging
import os
import time

import dash
from flask import g, request

from layout import layout
from logging_config import get_logger, log_event

log = get_logger(__name__)

app = dash.Dash(__name__)

server = app.server

app.layout = layout


@server.before_request
def record_request_start():
    g.request_started_at = time.monotonic()


@server.after_request
def log_request(response):
    started_at = g.get("request_started_at")
    log_event(log, logging.INFO, "Request completed",
              method=request.method,
              path=request.path,
              status_code=response.status_code,
              duration_ms=round((time.monotonic() - started_at) * 1000) if started_at else None)
    return response


PORT = os.environ.get('PORT')

log_event(log, logging.INFO, "Dashboard started", port=PORT)

if __name__ == '__main__':
    app.run_server(debug=False, port=PORT)
