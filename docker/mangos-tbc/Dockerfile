FROM ubuntu:24.04 AS build

ARG CMANGOS_REPO=https://github.com/cmangos/mangos-tbc.git
ARG CMANGOS_REF=master
ARG BUILD_JOBS=6
ARG PCH=0
ARG BUILD_GAME_SERVER=ON
ARG BUILD_LOGIN_SERVER=ON
ARG BUILD_SCRIPTDEV=ON
ARG BUILD_EXTRACTORS=ON
ARG BUILD_DEPRECATED_PLAYERBOT=OFF

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
      ca-certificates \
      cmake \
      g++ \
      gcc \
      git \
      libace-dev \
      libboost-filesystem-dev \
      libboost-program-options-dev \
      libboost-regex-dev \
      libboost-serialization-dev \
      libboost-thread-dev \
      libbz2-dev \
      libmariadb-dev \
      libmariadb-dev-compat \
      libncurses-dev \
      libreadline-dev \
      libssl-dev \
      make \
      zlib1g-dev \
    && rm -rf /var/lib/apt/lists/*

RUN git clone --depth 1 --branch "${CMANGOS_REF}" "${CMANGOS_REPO}" /src/cmangos
COPY docker/mangos-tbc/patches /tmp/cmangos-patches
RUN for patch in /tmp/cmangos-patches/*.patch; do \
      [ -e "$patch" ] || continue; \
      git -C /src/cmangos apply "$patch"; \
    done

RUN cmake -S /src/cmangos -B /build/cmangos \
      -DCMAKE_INSTALL_PREFIX=/opt/cmangos \
      -DBUILD_GAME_SERVER="${BUILD_GAME_SERVER}" \
      -DBUILD_LOGIN_SERVER="${BUILD_LOGIN_SERVER}" \
      -DBUILD_SCRIPTDEV="${BUILD_SCRIPTDEV}" \
      -DBUILD_EXTRACTORS="${BUILD_EXTRACTORS}" \
      -DBUILD_DEPRECATED_PLAYERBOT="${BUILD_DEPRECATED_PLAYERBOT}" \
      -DPCH="${PCH}" \
      -DDEBUG=0 \
    && cmake --build /build/cmangos --parallel "${BUILD_JOBS}" \
    && cmake --install /build/cmangos

FROM ubuntu:24.04 AS runtime

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
      ca-certificates \
      libace-7.1.2t64 \
      libboost-filesystem1.83.0 \
      libboost-program-options1.83.0 \
      libboost-regex1.83.0 \
      libboost-serialization1.83.0 \
      libboost-thread1.83.0 \
      libbz2-1.0 \
      libmariadb3 \
      libncurses6 \
      libreadline8t64 \
      libssl3 \
      zlib1g \
    && rm -rf /var/lib/apt/lists/* \
    && mkdir -p /etc/cmangos /opt/cmangos/data /var/log/cmangos

COPY --from=build /opt/cmangos /opt/cmangos

WORKDIR /opt/cmangos
