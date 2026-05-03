FROM ubuntu:24.04 AS build

ARG CMANGOS_REPO=https://github.com/cmangos/mangos-tbc.git
ARG CMANGOS_REF=master

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
      ca-certificates \
      cmake \
      g++ \
      gcc \
      git \
      libace-dev \
      libbz2-dev \
      libmariadb-dev \
      libncurses-dev \
      libreadline-dev \
      libssl-dev \
      make \
      zlib1g-dev \
    && rm -rf /var/lib/apt/lists/*

RUN git clone --depth 1 --branch "${CMANGOS_REF}" "${CMANGOS_REPO}" /src/cmangos

RUN cmake -S /src/cmangos -B /build/cmangos \
      -DCMAKE_INSTALL_PREFIX=/opt/cmangos \
      -DBUILD_EXTRACTORS=ON \
      -DPCH=1 \
      -DDEBUG=0 \
    && cmake --build /build/cmangos --parallel \
    && cmake --install /build/cmangos

FROM ubuntu:24.04 AS runtime

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
      ca-certificates \
      libace-7.0 \
      libbz2-1.0 \
      libmariadb3 \
      libncurses6 \
      libreadline8 \
      libssl3 \
      zlib1g \
    && rm -rf /var/lib/apt/lists/* \
    && mkdir -p /etc/cmangos /opt/cmangos/data /var/log/cmangos

COPY --from=build /opt/cmangos /opt/cmangos

WORKDIR /opt/cmangos

