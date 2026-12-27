FROM docker.io/gitlab/gitlab-runner:v19.6.3
USER root
RUN apt-get update && apt-get install -y --no-install-recommends python3 python3-tomlkit ca-certificates rsync jq unzip && rm -rf /var/lib/apt/lists/*
COPY app/start.py /usr/local/bin/ha-runner-start
RUN chmod 0755 /usr/local/bin/ha-runner-start
# Replace upstream entrypoint, which selects a runner user unable to write some
# HA Core-created configuration files. This is root inside the protected app.
ENTRYPOINT ["/usr/local/bin/ha-runner-start"]
