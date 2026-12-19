FROM scratch
ADD rootfs.tar /
RUN mkdir -p /tmp /sandbox /home/sandbox /var/tmp && chmod 1777 /tmp /var/tmp && (getent group sandbox || groupadd -g 1500 sandbox) && (id sandbox || useradd -u 1500 -g 1500 -d /home/sandbox -s /bin/bash sandbox) && chown sandbox:sandbox /sandbox /home/sandbox
WORKDIR /sandbox
CMD ["/bin/bash"]
