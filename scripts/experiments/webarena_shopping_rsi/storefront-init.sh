#!/bin/sh
# PID 1 inside the disposable x86_64 Shopping guest. The host uses systemd --user.
set -eu
export PATH=/usr/share/java/elasticsearch/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
export ES_HOME=/usr/share/java/elasticsearch PHP_INI_DIR=/usr/local/etc/php
export ES_JAVA_OPTS="-Xms512m -Xmx512m" NGINX_WORKER_PROCESSES=2
export MYSQL_INNODB_BUFFER_POOL_SIZE=256M MYSQL_MAX_CONNECTIONS=20
export HOME=/root
mount -t proc proc /proc 2>/dev/null || true
mount -t sysfs sysfs /sys 2>/dev/null || true
mount -t devtmpfs dev /dev 2>/dev/null || true
mkdir -p /dev/pts /dev/shm /run
mount -t devpts devpts /dev/pts
mount -t tmpfs tmpfs /dev/shm
ip link set lo up
ip link set eth0 up
ip addr add 10.0.2.15/24 dev eth0
ip route add default via 10.0.2.2
echo 262144 > /proc/sys/vm/max_map_count
for config in /etc/supervisor.d/env-ctrl*.ini; do
    [ ! -e "$config" ] || mv "$config" "$config.disabled"
done
port=$(sed -n 's/.*shopping_port=\([0-9]*\).*/\1/p' /proc/cmdline)
test -n "$port"
url="http://127.0.0.1:$port/"
(
    cd /var/www/magento2
    export MYSQL_PWD=$(php -r '$c=require "app/etc/env.php";echo $c["db"]["connection"]["default"]["password"];')
    user=$(php -r '$c=require "app/etc/env.php";echo $c["db"]["connection"]["default"]["username"];')
    db=$(php -r '$c=require "app/etc/env.php";echo $c["db"]["connection"]["default"]["dbname"];')
    until mysql -u "$user" "$db" -e 'select 1' >/dev/null 2>&1; do sleep 2; done
    mysql -u "$user" "$db" -e "UPDATE core_config_data SET value='$url' WHERE path IN ('web/secure/base_url','web/unsecure/base_url')"
    unset MYSQL_PWD
    php bin/magento cache:flush
    echo 'Shopping base URL configured'
) &
exec /custom-entrypoint.sh supervisord -n -j /supervisord.pid
