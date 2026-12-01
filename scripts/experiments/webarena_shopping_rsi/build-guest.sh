#!/usr/bin/env bash
# Build a private qcow2 disk from a flattened, digest-pinned Shopping image.
# Inputs are relative to the provisioning directory. Never modifies a host service.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
tools_dir="$PWD/toolchain/root/usr"
export LD_LIBRARY_PATH="$tools_dir/lib/aarch64-linux-gnu"
test -f shopping.tar
test ! -e shopping.qcow2
test ! -e shopping.raw
mkdir -p fs
test -z "$(ls -A fs)"
"$tools_dir/bin/fakeroot-sysv" -l "$tools_dir/lib/aarch64-linux-gnu/libfakeroot/libfakeroot-sysv.so" \
    -f "$tools_dir/bin/faked-sysv" -- bash -eu -c '
        tar --extract --file=shopping.tar --numeric-owner --same-owner --directory=fs --exclude=run/crond.reboot
        install -m 755 "$1/storefront-init.sh" fs/shopping-init
        truncate -s 32G shopping.raw
        /usr/sbin/mke2fs -q -F -t ext4 -m 0 -d fs shopping.raw
    ' _ "$here"
"$tools_dir/bin/qemu-img" convert -f raw -O qcow2 shopping.raw shopping.qcow2
