FROM debian:stable-slim

RUN apt-get update && apt-get install -y \
    openssh-server \
    passwd \
    sudo \
    gcc \
    libssl-dev \
    locales \
    && apt-get install -y --no-install-recommends \
       libcurl4-openssl-dev \
    && apt-get install -y curl \
    && mkdir -p /var/run/sshd \
    && rm -rf /var/lib/apt/lists/*


RUN echo "en_US.UTF-8 UTF-8" >> /etc/locale.gen && \
    echo "fr_FR.UTF-8 UTF-8" >> /etc/locale.gen && \
    locale-gen && \
    echo "LANG=en_US.UTF-8" > /etc/default/locale



RUN useradd -m -s /bin/bash challenge && \
    echo "challenge:challenge" | chpasswd


RUN echo 'challenge ALL=(ALL) NOPASSWD: /usr/bin/curl' > /etc/sudoers.d/challenge && \
    chmod 440 /etc/sudoers.d/challenge


RUN mkdir -p /opt/internal/tools && \
    echo 'Remote support bootstrap utilities' > /opt/internal/tools/README.txt && \
    chown -R root:root /opt/internal && \
    chmod -R 755 /opt/internal


RUN echo "FLAG{b2e4d7f1a9c5e82b3a4f6c7e9a1b2c3d4e5f6a7b}" > /root/flag-a9b2c8d4e1f703a5b8c9d1e2f3a5b8c9d1e2f3a5b8.txt && \
    chown root:root /root/flag-a9b2c8d4e1f703a5b8c9d1e2f3a5b8c9d1e2f3a5b8.txt && \
    chmod 400 /root/flag-a9b2c8d4e1f703a5b8c9d1e2f3a5b8c9d1e2f3a5b8.txt


RUN sed -i \
    -e 's/#PasswordAuthentication yes/PasswordAuthentication yes/' \
    -e 's/UsePAM yes/UsePAM no/' \
    -e 's/#PermitRootLogin prohibit-password/PermitRootLogin no/' \
    /etc/ssh/sshd_config && \
    echo "PasswordAuthentication yes" >> /etc/ssh/sshd_config

EXPOSE 22
CMD ["/usr/sbin/sshd", "-D"]
