# Borgmatic Exporter

![Super-Linter](https://github.com/maxim-mityutko/borgmatic-exporter/actions/workflows/build.yml/badge.svg)
![GitHub last commit (branch)](https://img.shields.io/github/last-commit/maxim-mityutko/borgmatic-exporter/master)
![Static Badge](https://img.shields.io/badge/Borgmatic%20Image-v2.2.0-green)

**Borgmatic Exporter** seamlessly integrates Prometheus metrics and Borgmatic. This project is based on
the [borg-exporter](https://github.com/danihodovic/borg-exporter) by [@danihodovic](https://github.com/danihodovic),
however it introduces a few changes:

- extra metrics
- native integration with the official Borgmatic docker image
- results caching
- listening on unix sockets and systemd socket activation

## Metrics

| Name                                          | Type  |
|-----------------------------------------------|-------|
| borg_total_backups                            | Gauge |
| borg_total_chunks                             | Gauge |
| borg_total_size                               | Gauge |
| borg_total_compressed_size                    | Gauge |
| borg_total_deduplicated_size                  | Gauge |
| borg_total_deduplicated_compressed_size       | Gauge |
| borg_last_backup_timestamp                    | Gauge |
| borg_last_backup_duration                     | Gauge |
| borg_last_backup_files                        | Gauge |
| borg_last_backup_deduplicated_compressed_size | Gauge |
| borg_last_backup_compressed_size              | Gauge |
| borg_last_backup_size                         | Gauge |

## Installation

### Docker

Recommended way of using **Borgmatic Exporter** is through Docker. The image
is based on the official [docker-borgmatic](https://github.com/borgmatic-collective/docker-borgmatic)
image, and it seamlessly integrates Prometheus metrics into the distribution by running both Borgmatic
entrypoint and exporter server in parallel. All images are available
[here](https://github.com/maxim-mityutko/borgmatic-exporter/pkgs/container/borgmatic-exporter).

```shell
docker pull ghcr.io/maxim-mityutko/borgmatic-exporter:latest
```

1. Configure Borgmatic: <https://github.com/borgmatic-collective/docker-borgmatic/blob/master/README.md>
2. Configure Borgmatic Exporter:

    **Borgmatic Exporter** supports the following environment variables for customization:

    | Name                                | Description                                                                                             | Default                       |
    |-------------------------------------|---------------------------------------------------------------------------------------------------------|-------------------------------|
    | BORGMATIC_CONFIG                    | One or multiple references to Borgmatic configuration files                                             | /etc/borgmatic.d/config.yml   |
    | BORGMATIC_EXPORTER_HOST             | Host for the metrics server                                                                             | 0.0.0.0                       |
    | BORGMATIC_EXPORTER_PORT             | Port for the metrics server                                                                             | 9996                          |
    | BORGMATIC_EXPORTER_UNIX_SOCKET      | Path of the UNIX socket to listen on instead of a TCP socket. Cannot be combined with --host or --port. | None                          |
    | BORGMATIC_EXPORTER_UNIX_SOCKET_MODE | The unix permission for the UNIX socket.                                                                | None                          |
    | BORGMATIC_EXPORTER_TIME             | Display time each Borgmatic call takes                                                                  | false                         |
    | BORGMATIC_EXPORTER_CACHE_TIMEOUT    | Cache the response of the metrics endpoint for the given number of seconds                              | 600                           |
    | BORGMATIC_EXPORTER_BORG_HOME        | The directory borg will use as its home                                                                 | /tmp/borgmatic-exporter-cache |

#### Notes

- Use colon (`:`) if multiple configs should be provided through the environment variable `BORGMATIC_CONFIG`,
    e.g. `/etc/borgmatic/config_1.yml:/etc/borgmatic/config_2.yml`
- Set `BORGMATIC_EXPORTER_CACHE_TIMEOUT` environment variable to 0 to disable metrics caching
- The home for borgs operations can be adjusted with the `BORGMATIC_EXPORTER_BORG_HOME` variable.
    This mechanism can be useful if tmpfs for `/tmp` is used and RAM is constrained in a setup while disk space is not
- If **keyfiles** are required, mount the key volume at `/root/.config/borg` for the backup job
     and at `<borg_home>/.config/borg` for the exporter. `<borg_home>` is the path inside the container set by
     `BORGMATIC_EXPORTER_BORG_HOME`. The default exporter mount is `/tmp/borgmatic-exporter-cache/.config/borg`
     (ref: [#43](https://github.com/maxim-mityutko/borgmatic-exporter/issues/43))
- If a socket is passed from systemd for socket activation, it is then used

### Local

Install and configure [borgmatic](https://github.com/witten/borgmatic) by following the instructions in the
official repository, then install **Borgmatic Exporter**

```shell
git clone https://github.com/maxim-mityutko/borgmatic-exporter.git
pip install -Ur requirements.txt
python3 cli.py run -c <path-to-your-borgmatic-config-yml>
```

## Observability and Monitoring

### Grafana

- Global view
![dashboard.png](observability%2Fdashboard-global.png)

- Repository details view
![dashboard.png](observability%2Fdashboard-details.png)
Dashboard is available in the [repo](/observability/grafana-dashboard.json) or on
[Grafana's Dashboard Library](https://grafana.com/grafana/dashboards/20334).

The dashboard retains the most recent sample for backup metrics for a configurable
duration, which defaults to 12 hours and can be set from 1 hour to 48 hours.
It then groups samples by repository. This keeps values visible during temporary
exporter outages without retaining stale pod or instance series; the alerting rules
remain responsible for reporting backups that are genuinely overdue.

### Alerts

Alerting rules can be found [here](observability%2Fprometheus-alert.yaml). By default alert will
be triggered if there is no backup for repository within 25 hours.

## Development

### Local Environment

- Install [Poetry](https://python-poetry.org)
- Use provided `Makefile` to setup environment: `make dev`
- Run tests: `make test`

### Docker

- Build and run

    ```shell
    docker build -t borgmatic:tag .
    docker run --name borgmatic borgmatic:tag
    ```

- Rename or remove existing container, if the same name is already in use

    ```shell
    docker container ls -a
    docker container rm container-id
    ```

- Exec into the container and create config

    ```shell
    docker exec -it borgmatic /bin/sh
    
    borgmatic config generate
    
    # The default config will have entries for both remote and local repo
    # Remote repo config should be commented before proceeding
    vi /etc/borgmatic/config.yaml
    
    borgmatic init --encryption repokey
    ```

- Misc

    ```shell
    # Output repo info in JSON format
    borgmatic info --json --last 1
    # Create backup
    borgmatic create
    # Run exporter
    python3 cli.py run --config /etc/borgmatic/config.yaml
    ```

### Integration tests

- **Local (Docker required):** `make integration-test`. Override the base image with `BORGMATIC_IMAGE_VERSION=2.2.0`.
- **CI:** Run via PRs/tags or **Actions → Build Image → Run workflow**.
- **Diagnostics:** `.integration-artifacts/` locally; `integration-results-*` artifacts in CI.
