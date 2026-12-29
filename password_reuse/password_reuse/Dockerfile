FROM debian:stable-slim

RUN apt-get update && apt-get install -y \
    openssh-server \
    passwd \
    && mkdir -p /var/run/sshd \
    && rm -rf /var/lib/apt/lists/*

RUN useradd -m -s /bin/bash challenge && echo "challenge:challenge" | chpasswd
RUN echo 'root:V7m#Q2p!L9x@R4kZ' | chpasswd

RUN mkdir -p /var/mail/
COPY ./mail/ /var/mail/

RUN chown -R challenge:challenge /var/mail && \
    find /var/mail/ -type f -exec chmod 644 {} \;


RUN echo "FLAG{7f2c9e14a8d3b6c0f5e1a92d4c8b7f0a3e6d1c4b}" > /root/flag.txt && \
    chown root:root /root/flag.txt && \
    chmod 400 /root/flag.txt


RUN sed -i 's/#PasswordAuthentication yes/PasswordAuthentication yes/' /etc/ssh/sshd_config && \
    sed -i 's/UsePAM yes/UsePAM no/' /etc/ssh/sshd_config && \
    sed -i 's/#PermitRootLogin prohibit-password/PermitRootLogin yes/' /etc/ssh/sshd_config

EXPOSE 22

CMD ["/usr/sbin/sshd", "-D"]
