FROM debian:trixie-slim
RUN apt-get update && apt-get install -y --no-install-recommends freecad-python3 && rm -rf /var/lib/apt/lists/*
ARG CAD_UID=1000
ARG CAD_GID=1000
RUN groupadd --gid "${CAD_GID}" cad && useradd --uid "${CAD_UID}" --gid cad --home-dir /tmp --no-create-home cad
ENV PYTHONPATH=/usr/lib/freecad/lib XDG_CONFIG_HOME=/tmp XDG_CACHE_HOME=/tmp
USER ${CAD_UID}:${CAD_GID}
WORKDIR /app
ENTRYPOINT ["/usr/bin/python3","-B","-m","mechdesign.worker"]
