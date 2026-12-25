# A workshop image for building and writing Rattle programs.
# Builds Anthropic's open-source Rattle compiler. Not affiliated with or endorsed by Anthropic.
#
# Pinned so the image builds the same way on another machine: the base image digest,
# the apt snapshot date, rustup and bazelisk by checksum, and Claude Code by version.
# Two exceptions: the first ca-certificates comes from the live archive (see below),
# and Claude Code's installer script is fetched without a checksum.
# The Rust toolchain itself is pinned by antt/rust-toolchain.toml in the Rattle repo.

FROM docker.io/library/ubuntu:26.04@sha256:a8417def3fc37c2d8cf513fe69ef871d415a45a27847779fae461c5047710edd

# The container user's IDs. build-image.sh sets them to yours, so files in projects/ stay yours.
ARG USER_UID=1000
ARG USER_GID=1000

# Ubuntu's package archive as it was on this date (https://snapshot.ubuntu.com).
ARG APT_SNAPSHOT=20261218T000000Z

ARG RUSTUP_VERSION=1.29.4
ARG RUSTUP_SHA256=dd881cd289f588cae10e098b675fe77e2dc66cba7246a2ef2381f33a0f363c13
ARG BAZELISK_VERSION=v1.31.0
ARG BAZELISK_SHA256=37c6c243a5a0d2cb6a16a74012c108c47ae9eb5c0455251881e66e7f393a4ce1

# "stable", "latest" or an exact version such as 2.1.0.
ARG CLAUDE_CODE_VERSION=2.1.345

ENV DEBIAN_FRONTEND=noninteractive LANG=C.UTF-8

# The snapshot server needs HTTPS, and the base image has no CA certificates, so those come first.
# Without them apt skips the snapshot silently and installs today's packages instead.
RUN apt-get update \
 && apt-get install -y --no-install-recommends ca-certificates \
 && apt-get update --snapshot "$APT_SNAPSHOT" -o APT::Update::Error-Mode=any \
 && apt-get install -y --no-install-recommends --snapshot "$APT_SNAPSHOT" \
      build-essential git curl ca-certificates python3 zip unzip \
 && rm -rf /var/lib/apt/lists/*

# Ubuntu's image ships a user "ubuntu" with UID 1000, which would collide with yours.
RUN (userdel -r ubuntu 2>/dev/null || true) \
 && (getent group "$USER_GID" >/dev/null || groupadd -g "$USER_GID" rattle) \
 && useradd -m -u "$USER_UID" -g "$USER_GID" -s /bin/bash rattle \
 && mkdir -p /toolchain /work \
 && chown "$USER_UID:$USER_GID" /toolchain /work

# Bazelisk, installed as "bazel". It downloads the Bazel version a project names in .bazelversion.
RUN curl -fsSLo /usr/local/bin/bazel \
      "https://github.com/bazelbuild/bazelisk/releases/download/${BAZELISK_VERSION}/bazelisk-linux-amd64" \
 && echo "${BAZELISK_SHA256}  /usr/local/bin/bazel" | sha256sum -c - \
 && chmod 755 /usr/local/bin/bazel \
 && printf 'startup --output_user_root=/toolchain/bazel\n' > /etc/bazel.bazelrc

COPY in-container/ /usr/local/bin/

USER rattle

# Rust, Cargo and Bazel keep their downloads and caches on the rattle-toolchain volume, mounted at /toolchain.
ENV RUSTUP_HOME=/toolchain/rustup \
    CARGO_HOME=/toolchain/cargo \
    BAZELISK_HOME=/toolchain/bazelisk \
    PATH=/toolchain/src/rattle/rattle/build:/toolchain/cargo/bin:/home/rattle/.local/bin:$PATH

# rustup only. The pinned nightly is installed into the volume when the build starts.
RUN curl -fsSLo /tmp/rustup-init \
      "https://static.rust-lang.org/rustup/archive/${RUSTUP_VERSION}/x86_64-unknown-linux-gnu/rustup-init" \
 && echo "${RUSTUP_SHA256}  /tmp/rustup-init" | sha256sum -c - \
 && chmod 755 /tmp/rustup-init \
 && /tmp/rustup-init -y --no-modify-path --profile minimal --default-toolchain none \
 && rm /tmp/rustup-init

# Claude Code, from Anthropic's official installer. It gets its own login inside the container.
RUN curl -fsSLo /tmp/claude-install.sh https://claude.ai/install.sh \
 && bash /tmp/claude-install.sh "$CLAUDE_CODE_VERSION" \
 && rm /tmp/claude-install.sh

WORKDIR /work
CMD ["bash"]
