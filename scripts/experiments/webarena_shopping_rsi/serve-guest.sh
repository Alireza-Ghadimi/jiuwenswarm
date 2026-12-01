#!/usr/bin/env bash
# Run in the dedicated storefront data directory using a transient systemd user unit.
set -euo pipefail
umask 077
port=$1
monitor=$2
tools_dir="$PWD/toolchain/root/usr"
export LD_LIBRARY_PATH="$tools_dir/lib/aarch64-linux-gnu"
export QEMU_MODULE_DIR="$LD_LIBRARY_PATH/qemu"
exec "$tools_dir/bin/qemu-system-x86_64" -name webarena-shopping-rsi \
    -machine pc,accel=tcg -cpu max -m 4096 -smp 4 -no-reboot \
    -bios "$tools_dir/share/seabios/bios-256k.bin" -L "$tools_dir/share/qemu" \
    -kernel vmlinuz-virt -initrd shopping-initramfs.gz \
    -append "console=ttyS0 root=/dev/vda rootfstype=ext4 rootflags=rw modules=virtio_pci,virtio_blk,virtio_net,ext4 init=/shopping-init shopping_port=$port" \
    -drive file=shopping.qcow2,format=qcow2,if=virtio \
    -netdev "user,id=shop,restrict=on,hostfwd=tcp:127.0.0.1:$port-:80" \
    -device virtio-net-pci,netdev=shop,romfile= -display none -vga none \
    -serial file:guest.log -monitor none -qmp "unix:$monitor,server=on,wait=off"
