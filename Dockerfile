ARG BORGMATIC_IMAGE_VERSION="latest"
ARG BORGMATIC_IMAGE="ghcr.io/borgmatic-collective/borgmatic:${BORGMATIC_IMAGE_VERSION}"
FROM ${BORGMATIC_IMAGE}
ARG BORGMATIC_IMAGE
ARG BORGMATIC_IMAGE_VERSION

LABEL org.opencontainers.image.source="https://github.com/maxim-mityutko/borgmatic-exporter"
LABEL org.opencontainers.image.base.name="${BORGMATIC_IMAGE}"
LABEL org.opencontainers.image.title="Borgmatic Exporter"
LABEL org.opencontainers.image.description="Borgmatic backup automation with Prometheus metrics for repository size, deduplication, archive counts and latest backup details. Supports multiple repositories and configurable metrics caching. Based on the official Borgmatic image version ${BORGMATIC_IMAGE_VERSION}."


COPY ./src exporter/src
COPY ./cli.py exporter/
COPY ./requirements.txt exporter/

# Copy S6-overlay configs
COPY --chmod=744 --link root/ /

# Won't be installing `poetry` into the image to reduce image size, instead `requirements.txt` will be used.
# Update requirements.txt manually with:
#       poetry export -f requirements.txt --output requirements.txt --without dev --without-hashes
# Or setup a pre-commit hook:
#       https://python-poetry.org/docs/pre-commit-hooks/#poetry-export

WORKDIR /exporter/

# The Borgmatic base image lags behind Alpine security updates (OpenSSL, OpenSSH, libpq, ...): upgrade.
# pip is only needed at build time: it vendors its own outdated copies of urllib3, msgpack and
# setuptools (pkg_resources), so remove it, and the bundled ensurepip wheel, after installing.
# msgpack itself stays as the base image ships it: borgbackup pins msgpack<=1.2.1 and refuses newer.
RUN apk upgrade --no-cache \
 && python3 -m pip install --no-cache -Ur requirements.txt \
 && python3 -c "import borg.helpers.msgpack as m; assert m.is_supported_msgpack(), 'msgpack not supported by borg'" \
 && python3 -m pip uninstall -y pip \
 && rm -rf /usr/local/lib/python3*/ensurepip/_bundled
RUN chmod 755 /exporter/cli.py

ENTRYPOINT ["/init"]
