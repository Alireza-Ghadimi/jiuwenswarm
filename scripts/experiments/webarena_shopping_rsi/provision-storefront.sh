#!/usr/bin/env bash
# Ubuntu arm64 GB10. Run once in an empty, private data directory.
set -euo pipefail
umask 077
here=$(cd "$(dirname "$0")" && pwd)
test "$(uname -m)" = aarch64
test -z "$(ls -A)"
mkdir toolchain initrd
(
    cd toolchain
    apt download qemu-system-x86 qemu-system-data qemu-system-common qemu-utils seabios \
        libfdt1 libpmem1 libslirp0 liburing2 libndctl6 libdaxctl1 fakeroot libfakeroot
    for package in *.deb; do dpkg-deb -x "$package" root; done
)
curl -fLsS https://github.com/google/go-containerregistry/releases/download/v0.20.6/go-containerregistry_Linux_arm64.tar.gz -o crane-tools.tar.gz
alpine=https://dl-cdn.alpinelinux.org/alpine/v3.21/releases/x86_64/netboot
for name in vmlinuz-virt initramfs-virt modloop-virt; do curl -fLsS "$alpine/$name" -o "$name"; done
sha256sum -c <<'HASHES'
fc0515857bc38e4ddd2d37a5ab03fb5959449c7b2d4ad759bcc1174ac0cad91b  crane-tools.tar.gz
65d640f2b04cfe36a714240a966071596b19fa60a0a9652ec76ab3a67993a823  vmlinuz-virt
c412a2a81a042b0ca1f9bda0b4dd8c1c0073a3cab8c57a15c9efa31dc632367d  initramfs-virt
2cdaaac9bf8e361fdaedd5340f4434e7923278186bda08beed015f0686956704  modloop-virt
HASHES
tar xzf crane-tools.tar.gz crane
./crane export am1n3e/webarena-verified-shopping@sha256:3e8cb9b945ea9b1c94ab26dba53e8d12dd0406abbf4bf686fd3bb2b6a5908feb shopping.tar
(cd initrd && gzip -dc ../initramfs-virt | cpio -idm --quiet --no-absolute-filenames)
unsquashfs -d modules modloop-virt 'modules/*/kernel/fs/ext4/*' 'modules/*/kernel/fs/jbd2/*' \
    'modules/*/kernel/fs/mbcache*' 'modules/*/kernel/lib/crc*'
cp -r modules/modules/. initrd/lib/modules/
depmod -b "$PWD/initrd" 6.12.115-0-virt
(cd initrd && find . -print0 | cpio --quiet --null -o -H newc | gzip -1 > ../shopping-initramfs.gz)
bash "$here/build-guest.sh"
