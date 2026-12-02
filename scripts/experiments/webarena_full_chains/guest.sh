#!/usr/bin/env bash
# Each guest gets a private volatile block device backed by compressed RAM.
set -eu
umask 077
tools_dir="$PWD/toolchain/root/usr"
ram_tools="$(cd ../../.. && pwd)/deps/volatile-ram/root/usr"
ram_lib="$ram_tools/lib/aarch64-linux-gnu"
mountpoint="$PWD/volatile"
ram_is_mounted() {
    findmnt --kernel --nocanonicalize --mountpoint "$mountpoint" --types fuse -n >/dev/null
}
# A stopped nbdfuse process can leave a disconnected mount which stat cannot inspect.
if ram_is_mounted; then fusermount3 -u "$mountpoint"; fi
mkdir -p "$mountpoint"
LD_LIBRARY_PATH="$ram_lib" "$ram_tools/bin/nbdfuse" -o kernel_cache "$mountpoint/ram.img" \
    --command "$ram_tools/bin/nbdkit" -s "$ram_lib/nbdkit/plugins/nbdkit-memory-plugin.so" 4G allocator=zstd &
ram_pid=$!
cleanup() {
    if ram_is_mounted; then fusermount3 -u "$mountpoint" || true; fi
    kill "$ram_pid" 2>/dev/null || true
    wait "$ram_pid" 2>/dev/null || true
}
trap cleanup EXIT
trap 'exit 143' TERM INT
for i in {1..100}; do
    if [[ -f "$mountpoint/ram.img" ]]; then break; fi
    kill -0 "$ram_pid" || exit 1
    sleep .1
done
test -f "$mountpoint/ram.img"
export LD_LIBRARY_PATH="$tools_dir/lib/aarch64-linux-gnu"
export QEMU_MODULE_DIR="$LD_LIBRARY_PATH/qemu"
"$tools_dir/bin/qemu-system-x86_64" -name webarena-shopping-rsi \
    -object memory-backend-file,id=pc.ram,size=4G,mem-path="$mountpoint/ram.img",share=on \
    -machine pc,memory-backend=pc.ram -accel tcg,tb-size=64 -cpu max -m 4096 -smp 4 -no-reboot \
    -bios "$tools_dir/share/seabios/bios-256k.bin" -L "$tools_dir/share/qemu" \
    -kernel vmlinuz-virt -initrd shopping-initramfs.gz \
    -append "console=ttyS0 root=/dev/vda rootfstype=ext4 rootflags=rw modules=virtio_pci,virtio_blk,virtio_net,ext4 init=/shopping-init shopping_port=$1" \
    -drive file=shopping.qcow2,format=qcow2,if=virtio \
    -netdev "user,id=shop,restrict=on,hostfwd=tcp:127.0.0.1:$1-:80" \
    -device virtio-net-pci,netdev=shop,romfile= -display none -vga none \
    -serial file:guest.log -monitor none -qmp "unix:$PWD/qmp,server=on,wait=off" -loadvm shopping-clean-v1 &
guest_pid=$!
wait "$guest_pid"
