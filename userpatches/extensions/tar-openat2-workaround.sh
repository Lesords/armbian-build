# Workaround for build hosts whose qemu-user-static predates openat2(2)
# emulation (Ubuntu noble ships 8.2.2; openat2 support landed in qemu 9.2+).
#
# resolute's tar package (1.35+dfsg-5ubuntu1 and later) extracts via the
# openat2() syscall. Under the old emulator every chroot tar extraction dies
# with ENOSYS -- first victim is the linux-headers postinst restoring the
# build-time include/config sidecar (armbian/build#9425), which aborts the
# whole image build.
#
# Fix: replace the chroot's tar with noble's 1.35+dfsg-3build1 arm64 build,
# which predates the openat2 patch. Verified to extract .armbian-build.tar.gz
# cleanly under qemu 8.2.2. Real hardware implements openat2, so an on-device
# `apt upgrade` restores the distro tar afterwards.
#
# The host binfmt registration carries the F flag (interpreter pinned at
# registration), so swapping the emulator deployed into the chroot has no
# effect -- the guest-side tar swap is the only user-local fix.
function pre_install_kernel_debs() {
	declare tar_override="${USERPATCHES_PATH}/static/tar-1.35-noble-arm64"
	if [[ ! -x "${tar_override}" ]]; then
		display_alert "tar-openat2-workaround: override binary missing, skipping" "${tar_override}" "wrn"
		return 0
	fi
	display_alert "openat2 workaround: replacing chroot tar" "${SDCARD}/usr/bin/tar" "info"
	run_host_command_logged cp -pv "${tar_override}" "${SDCARD}/usr/bin/tar"
	run_host_command_logged chmod 755 "${SDCARD}/usr/bin/tar"
}
