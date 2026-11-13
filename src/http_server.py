from pathlib import Path
from flask import Blueprint, Flask, current_app, request
from flask_caching import Cache
from loguru import logger
from prometheus_client.exposition import choose_encoder
from waitress import serve

from src.metrics import collect, create_metrics

blueprint = Blueprint("borg_exporter", __name__)
cache = Cache()


@blueprint.route("/")
def index():
    return """
        <!doctype html>
        <html lang="en">
          <head>
            <!-- Required meta tags -->
            <meta charset="utf-8">
            <title>borgmatic-exporter</title>
          </head>
          <body>
            <h1>Borgmatic Exporter</h1>
            <p><a href="/metrics">Metrics</a></p>
          </body>
        </html>
    """


@blueprint.route("/metrics")
@cache.cached()
def metrics():
    borgmatic_config = current_app.config["borgmatic_config"]
    registry = current_app.config["registry"]
    borg_home = current_app.config["borg_home"]
    collect(borgmatic_config, registry, borg_home)
    encoder, content_type = choose_encoder(request.headers.get("accept"))
    output = encoder(current_app.config["registry"])
    return output, 200, {"Content-Type": content_type}


def start_http_server(
    borgmatic_configs,
    registry,
    host,
    port,
    unix_socket,
    unix_socket_mode,
    systemd_sockets,
    cache_timeout,
    borg_home: Path,
):
    if isinstance(borgmatic_configs, str):
        borgmatic_configs = (borgmatic_configs,)
    app = Flask(__name__)
    app.config["registry"] = create_metrics(registry)
    app.config["borgmatic_config"] = borgmatic_configs
    app.config["borg_home"] = borg_home
    app.register_blueprint(blueprint)

    if cache_timeout == 0:
        cache.init_app(app, config={"CACHE_TYPE": "NullCache"})
        logger.info("Exporter cache is disabled...")
    else:
        cache.init_app(
            app,
            config={
                "CACHE_DEFAULT_TIMEOUT": cache_timeout,
                "CACHE_TYPE": "SimpleCache",
            },
        )

    if systemd_sockets:
        logger.info(
            "Started borgmatic-exporter via systemd socket activation at='{}'",
            systemd_sockets,
        )
        serve(
            app,
            sockets=systemd_sockets,
            _quiet=True,
        )
    elif unix_socket is not None:
        logger.info("Started borgmatic-exporter at unix_socket='{}'", unix_socket)
        serve(
            app,
            unix_socket=unix_socket,
            unix_socket_perms=unix_socket_mode,
            _quiet=True,
        )
    else:
        logger.info("Started borgmatic-exporter at host='{}' - port='{}'", host, port)
        serve(app, host=host, port=port, _quiet=True)
